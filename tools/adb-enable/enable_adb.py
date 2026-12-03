#!/usr/bin/env python3
"""一键启用 ADB（USB 直连，B01–B04 通用）。

优先使用设备暴露的 AT 串口（如 /dev/ttyUSB3，B01–B03 常见）；没有可用串口
时回退到 19d2:0534 factory 组合的 libusb AT 接口（B04 等）。流程：

  写 /tmp/usb_dbg.sh -> 回读校验 -> sh 执行 -> 等待 19d2:0581 -> 检查 adb

设备端脚本自动适配固件：探测两种 gadget 路径；支持 ECM 的固件会额外启用
usblan0 并加入 br0（主机经 USB 可打开管理页），不支持则只用 adb,serial,diag。

注意：
- 串口返回 EBUSY 通常是被宿主 ModemManager 占用，先执行
  `sudo systemctl stop ModemManager`（测完再 start）。
- 运行时覆盖，不写 NV；重启后需要重跑。
- 主机同时连接多台 19d2 设备时，adb 判断可能落到其它设备；请只保留目标
  设备，或显式指定 --port 并用 --force。
"""

import argparse
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from atlib import (  # noqa: E402
    ADB_PID,
    ATClient,
    FACTORY_PID,
    adb_devices,
    ensure_root,
    find_device,
    find_serial_at,
    has_adb_interface,
    load_script_lines,
    verify_remote_lines,
    wait_for_device,
    write_remote_lines,
)

REMOTE = "/tmp/usb_dbg.sh"
DEFAULT_SCRIPT = Path(__file__).with_name("device_usb_dbg.sh")


def adb_online():
    out = adb_devices()
    return any(" device" in line for line in out.splitlines() if not line.startswith("List of"))


def pick_transport(args):
    if not args.usb_only:
        candidates = [args.port] if args.port else None
        client, port, tried = find_serial_at(candidates)
        for path, detail in tried:
            print("[i] 串口 %s：%s" % (path, detail))
            if "EBUSY" in detail:
                print("[i]   可能被 ModemManager 占用：sudo systemctl stop ModemManager")
        if client is not None:
            print("[i] 使用串口 %s" % port)
            return client, port
        if args.port:
            raise SystemExit("[!] 指定的串口不可用：%s" % args.port)
        if args.serial_only:
            raise SystemExit("[!] 没有可用的 AT 串口（--serial-only）")

    dev = find_device(FACTORY_PID)
    if dev is None:
        raise SystemExit(
            "[!] 没有 AT 串口，也没有 19d2:0534（factory）。\n"
            "    B01–B03 可先用网页 SET_DEVICE_MODE 切到 factory（debug_enable=2）；\n"
            "    B04 需先写入 ro=factory 使其以 0534 启动。"
        )
    print("[i] 使用 libusb 19d2:0534 接口 0")
    return ATClient(dev), "usb:0534"


def main():
    parser = argparse.ArgumentParser(description="一键启用 ADB（B01–B04 通用，USB 直连）")
    parser.add_argument("--script", default=str(DEFAULT_SCRIPT), help="设备端切换脚本")
    parser.add_argument("--port", help="显式指定 AT 串口，如 /dev/ttyUSB3")
    parser.add_argument("--serial-only", action="store_true", help="只用串口，不回退 0534")
    parser.add_argument("--usb-only", action="store_true", help="只用 0534 libusb")
    parser.add_argument("--timeout", type=float, default=40.0, help="等待 0581/adb 的秒数")
    parser.add_argument("--no-verify", action="store_true", help="跳过 /tmp/usb_dbg.sh 回读校验")
    parser.add_argument("--dry-run", action="store_true", help="只写入并校验，不执行")
    parser.add_argument("--skip-adb-check", action="store_true", help="不调用 adb devices")
    parser.add_argument("--force", action="store_true", help="即使 adb 已在线也执行")
    args = parser.parse_args()

    ensure_root()

    if not args.force and not args.dry_run and adb_online():
        print("[i] 已有 adb 设备在线（可能是其它设备）；如目标设备未启用，请加 --force。")
        print(adb_devices())
        return 0

    transport, desc = pick_transport(args)
    try:
        lines = load_script_lines(args.script)
        print("[i] 写入 %s（%d 行，目标 %s）" % (REMOTE, len(lines), desc))
        write_remote_lines(transport, lines, REMOTE)
        if not args.no_verify:
            ok, text = verify_remote_lines(transport, lines, REMOTE)
            if not ok:
                print("[!] 回读校验失败，已中止。回读内容：")
                print(text)
                return 2
            print("[i] 回读校验通过")
        if args.dry_run:
            print("[i] --dry-run：不执行切换脚本")
            return 0
        print("[i] 执行 sh %s（USB 会短暂断开）" % REMOTE)
        try:
            transport.shell("sh " + REMOTE, idle=0.5, max_wait=2.0)
        except Exception:
            pass
    finally:
        transport.close()

    print("[i] 等待 19d2:0581 与 adb（最多 %.0f 秒）…" % args.timeout)
    deadline = time.time() + args.timeout
    dev = None
    while time.time() < deadline:
        dev = find_device(ADB_PID)
        if dev is not None and has_adb_interface(dev) and (args.skip_adb_check or adb_online()):
            break
        time.sleep(1.0)
    else:
        print("[!] 超时：未确认 19d2:0581 + adb。可断电重启后重试。")
        return 3

    print("[+] 已枚举 19d2:0581 且存在 adb 接口")
    if not args.skip_adb_check:
        print(adb_devices())
    return 0


if __name__ == "__main__":
    sys.exit(main())
