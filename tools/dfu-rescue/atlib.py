#!/usr/bin/env python3
"""MF936 公共 AT 库（B01–B04）。

- ATClient：pyusb 直连 19d2:0534 的 vendor bulk 接口（factory 组合）；
- SerialAT：/dev/ttyUSB* 等串口 AT（B01–B03 常用）。

依赖：pyusb 仅用于 libusb 通道；串口通道只用标准库 termios。
权限：访问 usbfs 需要 root；未以 root 运行时会通过 sudo 重新执行入口脚本。
"""

import os
import re
import select
import site
import sys
import time
from pathlib import Path

VID = 0x19D2
FACTORY_PID = 0x0534
ADB_PID = 0x0581
# adb 接口描述符：class ff / subclass 42 / protocol 01
ADB_IFACE = (0xFF, 0x42, 0x01)


def ensure_root():
    """非 root 时用 sudo 重新执行当前入口脚本（保留 PATH/PYTHONPATH）。"""
    if os.geteuid() == 0:
        return
    entry = os.path.abspath(sys.argv[0])
    paths = [p for p in (os.environ.get("PYTHONPATH"), site.getusersitepackages()) if p]
    envs = [
        "PYTHONPATH=" + os.pathsep.join(paths),
        "PATH=" + os.environ.get("PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"),
    ]
    print("[i] 访问 USB/DFU 需要 root，正在通过 sudo 重新执行…", file=sys.stderr)
    os.execvp("sudo", ["sudo", "env"] + envs + [sys.executable, entry] + sys.argv[1:])


def load_usb():
    try:
        import usb.core
        import usb.util
    except ImportError:
        print("[!] 缺少 pyusb，请先执行：python3 -m pip install --user pyusb", file=sys.stderr)
        sys.exit(3)
    return usb.core, usb.util


def find_device(pid=None, vid=VID):
    usb_core, _ = load_usb()
    return usb_core.find(idVendor=vid, idProduct=FACTORY_PID if pid is None else pid)


def wait_for_device(pid, timeout=30.0, interval=0.4):
    deadline = time.time() + timeout
    while time.time() < deadline:
        dev = find_device(pid)
        if dev is not None:
            return dev
        time.sleep(interval)
    return None


def _iter_interfaces(dev):
    for cfg in dev:
        for intf in cfg:
            yield cfg, intf


def describe(dev):
    lines = ["VID:PID = %04x:%04x" % (dev.idVendor, dev.idProduct)]
    for _, intf in _iter_interfaces(dev):
        lines.append(
            "  intf %d.%d class=%02x subclass=%02x protocol=%02x endpoints=%d"
            % (
                intf.bInterfaceNumber,
                intf.bAlternateSetting,
                intf.bInterfaceClass,
                intf.bInterfaceSubClass,
                intf.bInterfaceProtocol,
                intf.bNumEndpoints,
            )
        )
    return "\n".join(lines)


def has_adb_interface(dev):
    for _, intf in _iter_interfaces(dev):
        if (
            intf.bInterfaceClass,
            intf.bInterfaceSubClass,
            intf.bInterfaceProtocol,
        ) == ADB_IFACE:
            return True
    return False


class ATBase:
    """AT 传输的公共命令层；子类实现 drain/send_line/read_response/close。"""

    def at(self, line, **kwargs):
        self.drain()
        self.send_line(line)
        return self.read_response(**kwargs)

    def shell(self, command, **kwargs):
        """执行 AT+shell=<command>。

        实测（B04）：不能给参数加外层双引号，否则整串会被 shell 当成一个
        带引号的命令名（例如 "sh -c reboot" 不会执行 reboot）。
        """
        return self.at("AT+shell=" + command, **kwargs)

    def capture(self, command, tty="/dev/ttyGS0", **kwargs):
        """执行命令并把 stdout 重定向到 AT 通道后读回。"""
        text = self.at("AT+shell=%s > %s" % (command, tty), **kwargs)
        return strip_at_ok(text)


class ATClient(ATBase):
    """通过 libusb 访问 factory 组合的 AT bulk 接口（默认接口 0）。"""

    def __init__(self, dev, interface=0):
        usb_core, usb_util = load_usb()
        self.usb_core = usb_core
        self.usb_util = usb_util
        self.dev = dev
        self.interface = interface
        try:
            dev.set_configuration()
        except usb_core.USBError:
            pass
        cfg = dev.get_active_configuration()
        intf = cfg[(interface, 0)]
        try:
            usb_util.claim_interface(dev, interface)
        except usb_core.USBError as exc:
            if getattr(exc, "errno", None) == 16:  # EBUSY：先解绑内核驱动
                try:
                    usb_util.detach_kernel_driver(dev, interface)
                except Exception:
                    pass
                usb_util.claim_interface(dev, interface)
            else:
                raise
        self._intf = intf
        self.out = usb_util.find_descriptor(
            intf,
            custom_match=lambda e: usb_util.endpoint_direction(e.bEndpointAddress)
            == usb_util.ENDPOINT_OUT,
        )
        self.inn = usb_util.find_descriptor(
            intf,
            custom_match=lambda e: usb_util.endpoint_direction(e.bEndpointAddress)
            == usb_util.ENDPOINT_IN,
        )
        if self.out is None or self.inn is None:
            raise RuntimeError("接口 %d 缺少 bulk 端点" % interface)

    def close(self):
        try:
            self.usb_util.release_interface(self.dev, self.interface)
        except Exception:
            pass

    def drain(self, seconds=0.2):
        end = time.time() + seconds
        while time.time() < end:
            try:
                self.inn.read(512, timeout=50)
            except self.usb_core.USBTimeoutError:
                pass

    def send_line(self, line):
        self.out.write((line + "\r\n").encode("latin1"), timeout=2000)

    def read_response(self, idle=0.7, max_wait=6.0):
        """读到连续 idle 秒无数据为止；URC 会原样保留。"""
        buf = bytearray()
        deadline = time.time() + max_wait
        last = time.time()
        while time.time() < deadline:
            try:
                chunk = self.inn.read(4096, timeout=200)
                if chunk:
                    buf += bytes(chunk)
                    last = time.time()
            except self.usb_core.USBTimeoutError:
                if time.time() - last >= idle:
                    break
        return buf.decode("latin1", "replace")


class SerialAT(ATBase):
    """通过 /dev/ttyUSB*、/dev/ttyACM* 等串口访问 AT 通道（B01–B03 常用）。"""

    def __init__(self, port, baud=115200):
        import termios

        self.termios = termios
        self.port = port
        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            attrs = termios.tcgetattr(self.fd)
            attrs[0] &= ~(
                termios.IGNBRK
                | termios.BRKINT
                | termios.PARMRK
                | termios.ISTRIP
                | termios.INLCR
                | termios.IGNCR
                | termios.ICRNL
                | termios.IXON
            )
            attrs[1] &= ~termios.OPOST
            attrs[2] &= ~(termios.CSIZE | termios.PARENB)
            attrs[2] |= termios.CS8
            attrs[3] &= ~(
                termios.ECHO
                | termios.ECHONL
                | termios.ICANON
                | termios.ISIG
                | termios.IEXTEN
            )
            speed = getattr(termios, "B115200", termios.B115200)
            attrs[4] = attrs[5] = speed
            attrs[6][termios.VMIN] = 0
            attrs[6][termios.VTIME] = 0
            termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
            termios.tcflush(self.fd, termios.TCIOFLUSH)
        except Exception:
            os.close(self.fd)
            raise

    def close(self):
        try:
            os.close(self.fd)
        except OSError:
            pass

    def drain(self, seconds=0.2):
        end = time.time() + seconds
        while time.time() < end:
            ready, _, _ = select.select([self.fd], [], [], 0.05)
            if not ready:
                continue
            try:
                os.read(self.fd, 4096)
            except OSError:
                break

    def send_line(self, line):
        os.write(self.fd, (line + "\r\n").encode("latin1"))

    def read_response(self, idle=0.7, max_wait=6.0):
        buf = bytearray()
        deadline = time.time() + max_wait
        last = time.time()
        while time.time() < deadline:
            ready, _, _ = select.select([self.fd], [], [], 0.2)
            if ready:
                try:
                    chunk = os.read(self.fd, 4096)
                except OSError:
                    break
                if chunk:
                    buf += chunk
                    last = time.time()
            elif time.time() - last >= idle:
                break
        return buf.decode("latin1", "replace")


DEFAULT_SERIAL_PORTS = [
    "/dev/ttyUSB3",
    "/dev/ttyUSB2",
    "/dev/ttyUSB1",
    "/dev/ttyUSB0",
    "/dev/ttyACM0",
    "/dev/ttyACM1",
]


def open_serial_at(port):
    """打开并探测一个串口是否为 AT 通道；返回 (SerialAT|None, 说明)。"""
    try:
        client = SerialAT(port)
    except FileNotFoundError:
        return None, "不存在"
    except PermissionError:
        return None, "EACCES（需要 root 或 dialout 组）"
    except OSError as exc:
        if exc.errno == 16:
            return None, "EBUSY（可能被 ModemManager 占用）"
        return None, "open 失败：%s" % exc
    try:
        client.drain(0.1)
        client.send_line("AT")
        text = client.read_response(idle=0.4, max_wait=1.5)
        if "OK" in text or "ERROR" in text:
            return client, text.strip()
        client.close()
        return None, "无 AT 响应"
    except OSError as exc:
        client.close()
        return None, "probe 失败：%s" % exc


def find_serial_at(candidates=None):
    """按候选顺序探测 AT 串口；返回 (client|None, port|None, 记录列表)。"""
    candidates = candidates or DEFAULT_SERIAL_PORTS
    tried = []
    for port in candidates:
        if not os.path.exists(port):
            continue
        client, detail = open_serial_at(port)
        tried.append((port, detail))
        if client is not None:
            return client, port, tried
    return None, None, tried


def load_script_lines(path):
    """读取设备脚本，去掉注释/空行，供逐行写入设备。"""
    lines = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if "'" in line:
            raise SystemExit("[!] 脚本行包含单引号，无法用 echo 写入：%r" % line)
        if "%" in line:
            raise SystemExit("[!] 脚本行包含百分号，printf 会误解：%r" % line)
        lines.append(line)
    return lines


def line_to_write_command(line, remote, first=False):
    """把设备脚本的一行转换成 AT+shell 可执行的一条写文件命令。"""
    if first:
        return "echo '%s' > %s" % (line, remote)
    if "&" in line:
        # AT 解析器会截断 &，用 printf 的八进制转义写入
        return "printf '%s\\n' >> %s" % (line.replace("&", "\\046"), remote)
    return "echo '%s' >> %s" % (line, remote)


def write_remote_lines(at, lines, remote):
    at.shell("rm -f " + remote)
    for idx, line in enumerate(lines):
        at.shell(line_to_write_command(line, remote, idx == 0))


def verify_remote_lines(at, lines, remote):
    """回读远端脚本并按顺序做子序列匹配；返回 (ok, 回读文本)。"""
    text = at.capture("cat " + remote)
    got = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    idx = 0
    for want in lines:
        while idx < len(got) and got[idx].strip() != want.strip():
            idx += 1
        if idx >= len(got):
            return False, text
        idx += 1
    return True, text


_OK_RE = re.compile(r"\r?\n?\s*OK\s*\r?\n?\s*$")


def strip_at_ok(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _OK_RE.sub("", text)
    return text.strip("\n")


def _find_adb():
    """在 sudo 环境下也能找到用户目录里的 adb。"""
    import pwd
    import shutil

    candidates = []
    if os.environ.get("ADB"):
        candidates.append(os.environ["ADB"])
    candidates.append(shutil.which("adb"))
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        try:
            candidates.append(
                os.path.join(pwd.getpwnam(sudo_user).pw_dir, "Android/Sdk/platform-tools/adb")
            )
        except KeyError:
            pass
    candidates += ["/usr/local/bin/adb", "/usr/bin/adb"]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def adb_devices():
    import subprocess

    adb = _find_adb()
    if not adb:
        return "(未找到 adb 命令；可用 ADB=/path/to/adb 指定)"
    try:
        out = subprocess.run(
            [adb, "devices", "-l"], capture_output=True, text=True, timeout=15
        )
        return out.stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return "(adb devices 失败：%s)" % exc
