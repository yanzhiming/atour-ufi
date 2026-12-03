#!/usr/bin/env python3
"""B04 DFU 块读写工具（默认 alt=node，映射 0x58C0000 + 0x20000）。

设备处于 RAM U-Boot DFU（1337:0042）时使用；需要 root 与 dfu-util。
写操作必须显式加 --yes，并在写后自动回读比对。
"""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))  # atour-ufi 布局：atlib.py 同目录

from atlib import ensure_root

DEFAULT_ALT = "node"
DEFAULT_SIZE = 0x20000


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_dfu(args):
    proc = subprocess.run(
        ["dfu-util"] + args, capture_output=True, text=True, timeout=120
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    tail = "\n".join(output.strip().splitlines()[-8:])
    if proc.returncode != 0:
        raise SystemExit("[!] dfu-util 失败（rc=%d）：\n%s" % (proc.returncode, tail))
    return output


def require_device():
    output = run_dfu(["-l"])
    if "Found DFU" not in output:
        raise SystemExit("[!] 未发现 DFU 设备。请确认设备停在 1337:0042。")


def cmd_list(_args):
    require_device()
    print(run_dfu(["-l"]).strip())


def cmd_read(args):
    require_device()
    run_dfu(["-a", args.alt, "-U", args.out])
    size = os.path.getsize(args.out)
    if size != args.size:
        raise SystemExit("[!] 读回长度 %d != 期望 %d" % (size, args.size))
    print("[+] 已读取 %d 字节 -> %s" % (size, args.out))
    print("[i] sha256 %s" % sha256(args.out))


def cmd_write(args):
    size = os.path.getsize(args.input)
    if size != args.size:
        raise SystemExit("[!] 输入长度 %d != 期望 %d" % (size, args.size))
    if not args.yes:
        raise SystemExit("[!] 写 flash 需要显式加 --yes")
    require_device()
    print("[i] 输入 %s" % args.input)
    print("[i] sha256 %s" % sha256(args.input))
    run_dfu(["-a", args.alt, "-D", args.input])

    fd, tmp = tempfile.mkstemp(prefix="dfu-verify-", suffix=".bin")
    os.close(fd)
    try:
        run_dfu(["-a", args.alt, "-U", tmp])
        with open(args.input, "rb") as fh_a, open(tmp, "rb") as fh_b:
            same = fh_a.read() == fh_b.read()
        if not same:
            raise SystemExit("[!] 回读与写入不一致，请勿重启，先重写或回退备份")
        print("[+] 回读一致（sha256 %s）" % sha256(tmp))
    finally:
        os.unlink(tmp)


def main():
    parser = argparse.ArgumentParser(description="B04 DFU 块读写")
    sub = parser.add_subparsers(dest="action", required=True)

    sub.add_parser("list", help="列出 DFU alt")

    p = sub.add_parser("read", help="从设备读出一块")
    p.add_argument("--out", required=True)
    p.add_argument("--alt", default=DEFAULT_ALT)
    p.add_argument("--size", type=lambda v: int(v, 0), default=DEFAULT_SIZE)

    p = sub.add_parser("write", help="写入一块并回读校验")
    p.add_argument("--in", dest="input", required=True)
    p.add_argument("--alt", default=DEFAULT_ALT)
    p.add_argument("--size", type=lambda v: int(v, 0), default=DEFAULT_SIZE)
    p.add_argument("--yes", action="store_true")

    args = parser.parse_args()
    ensure_root()

    if shutil.which("dfu-util") is None:
        raise SystemExit("[!] 未安装 dfu-util")

    if args.action == "list":
        cmd_list(args)
    elif args.action == "read":
        cmd_read(args)
    else:
        cmd_write(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
