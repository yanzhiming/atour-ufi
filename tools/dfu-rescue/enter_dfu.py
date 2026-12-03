#!/usr/bin/env python3
"""进入 DFU 下载模式：等待 19d2:0256 窗口 → 上传 loader → 等待 1337:0042。

用法（loader 需要 root 操作 USB；非 root 时自动加 sudo 前缀）：

  sudo ./enter_dfu.py                 # 前提：设备已彻底关机（长按电源约 10 秒）
  sudo ./enter_dfu.py --timeout 20    # 窗口等待秒数（默认 15）
  sudo ./enter_dfu.py --e             # 仅限自有熔断设备救砖：stage2 被安全启动拒绝时

成功标志：主机枚举 19d2:0042；随后用 ./dfu_block.py list 验证 node alt。
上传前会校验 loader 三件套的 SHA256（见 loader/README.md）。
"""
import argparse
import glob
import hashlib
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LOADER_DIR = os.path.join(HERE, "loader")
SHA256 = {
    "loader": "7bb363f598838fd932cf34f1e9a1e237c38259161c6ed3d24bc6295e7c8fd18c",
    "openloader.bin": "7d1363f86fb86b3c985ec683c73909904d65c300356957675bb0f208cc7f0e6f",
    "u-boot.bin": "33ca05297b92a8d1ce3201695db73c6ac2262445a1f0258ea6f58fc44552ed78",
}
VID = "19d2"
PID_BOOT = "0256"   # 下载模式窗口
PID_DFU = "0042"    # RAM U-Boot DFU
PID_RUN = "0581"    # 正常运行态


def usb_present(vendor: str, product: str) -> bool:
    for idvendor in glob.glob("/sys/bus/usb/devices/*/idVendor"):
        base = idvendor[: -len("idVendor")]
        try:
            with open(idvendor) as f:
                v = f.read().strip().lower()
            with open(os.path.join(base, "idProduct")) as f:
                p = f.read().strip().lower()
        except OSError:
            continue
        if v == vendor.lower() and p == product.lower():
            return True
    return False


def verify_binaries() -> None:
    for name, want in SHA256.items():
        path = os.path.join(LOADER_DIR, name)
        if not os.path.isfile(path):
            sys.exit(f"missing file: {name}（见 loader/README.md）")
        with open(path, "rb") as f:
            got = hashlib.sha256(f.read()).hexdigest()
        if got != want:
            sys.exit(f"sha256 mismatch: {name}\n  want {want}\n  got  {got}")


def main() -> None:
    ap = argparse.ArgumentParser(description="wait for the 0256 window, upload the loader, wait for DFU")
    ap.add_argument("--timeout", type=int, default=15, help="0256 窗口等待秒数（默认 15）")
    ap.add_argument("--dfu-timeout", type=int, default=60, help="等待 1337:0042 枚举的秒数（默认 60）")
    ap.add_argument("--e", action="store_true", help="loader 附加 -e（安全启动绕过；仅限自有熔断设备救砖，风险自负）")
    args = ap.parse_args()

    verify_binaries()

    if usb_present(VID, PID_DFU):
        print("already in DFU (19d2:0042)；直接使用 ./dfu_block.py")
        return
    if usb_present(VID, PID_RUN):
        sys.exit("设备处于正常运行态（19d2:0581）；请彻底关机（长按电源约 10 秒）后再执行本脚本")

    print(f"waiting for boot window 19d2:{PID_BOOT} （上电后约 7 秒出现，窗口短暂）...")
    deadline = time.time() + args.timeout
    while not usb_present(VID, PID_BOOT):
        if time.time() >= deadline:
            sys.exit(f"未在 {args.timeout}s 内看到 19d2:{PID_BOOT}：确认已彻底关机后重新上电，"
                     f"或加大 --timeout 重试")
        time.sleep(0.2)

    loader = os.path.join(LOADER_DIR, "loader")
    cmd = ([]
           if os.geteuid() == 0
           else ["sudo"]) + [loader, "-1", os.path.join(LOADER_DIR, "openloader.bin"),
                             "-2", os.path.join(LOADER_DIR, "u-boot.bin")]
    if args.e:
        print("WARNING: -e 使用安全启动绕过，仅限自有熔断设备救砖；风险自负")
        cmd.append("-e")
    print("uploading loader...")
    subprocess.run(cmd, check=True)

    print(f"waiting for DFU 19d2:{PID_DFU}...")
    deadline = time.time() + args.dfu_timeout
    while not usb_present(VID, PID_DFU):
        if time.time() >= deadline:
            sys.exit(f"loader 已上传但未枚举 19d2:{PID_DFU}：查看 loader 输出；"
                     f"若 stage2 被安全启动拒绝且设备已熔断，改用 --e 重试")
        time.sleep(0.5)
    print("DFU ready (19d2:0042)。下一步：./dfu_block.py list")


if __name__ == "__main__":
    main()
