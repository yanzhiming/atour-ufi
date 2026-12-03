# ADB 启用工具

一键把设备 USB 组合切换为 ADB（`19d2:0581`）并启动 `adbd`：B01–B04 通用，USB 直连。切换为运行时覆盖、不写 NV，**设备重启后需重新执行**。

## 文件

| 文件 | 作用 |
| --- | --- |
| `enable_adb.py` | 主机侧入口：选择通道 → 写入并回读校验设备脚本 → 执行 → 等待 `19d2:0581` 枚举与 adb 在线 |
| `device_usb_dbg.sh` | 设备侧切换脚本（由主机脚本自动推送）：探测 gadget 路径，设置 0581 组合，可选启用 ECM 并接入 `br0`，启动 `adbd` |
| `atlib.py` | 公共库：AT 串口 / `19d2:0534` libusb 通道、远端写文件与回读校验 |

## 依赖

- 主机：`python3`、`adb`、sudo/root 权限；
- B04 的 `19d2:0534` USB 通道另需 pyusb：`python3 -m pip install --user pyusb`（串口通道不需要）。

## 用法

```sh
cd tools/adb-enable
sudo ./enable_adb.py      # 自动选择通道；切换时 USB 会短暂断开，属正常现象
adb devices               # 出现 19d2:0581 设备且状态为 device 即成功
```

常用参数：

| 参数 | 作用 |
| --- | --- |
| `--dry-run` | 只写入并回读校验，不执行切换 |
| `--port /dev/ttyUSB3` | 显式指定 AT 串口 |
| `--serial-only` / `--usb-only` | 强制单一通道 |
| `--force` | 已有其它 adb 设备在线时仍执行 |
| `--timeout <秒>` | 等待 `0581`/adb 的时间，默认 40 |

## 流程

1. 依次探测 `/dev/ttyUSB3` … `/dev/ttyACM*` 的 AT 通道（B01–B03 常见）；
2. 无可用串口时回退 `19d2:0534` factory 组合的 libusb AT 接口（B04）；
3. 通过 `AT+shell` 把 `device_usb_dbg.sh` 写入设备 `/tmp/usb_dbg.sh`，回读逐行校验后执行；
4. 等待 `19d2:0581` 枚举且存在 adb 接口（`ff/42/01`），并确认 `adb devices` 在线。

设备脚本自动探测两种 gadget 路径：

| 固件 | gadget 路径 |
| --- | --- |
| B01–B03 | `/sys/class/android_usb/android0` |
| B04 | `/sys/devices/virtual/android_usb/android0` |

固件支持 `ecm` 函数时启用 `ecm,adb,serial,diag`：新增 `usblan0` 并加入 `br0`，主机经设备 DHCP 取得 `192.168.0.2`，可直接打开 `http://192.168.0.1`；不支持则回退 `adb,serial,diag`。设备侧日志在 `/tmp/usb_dbg.log`。

## 注意

- 串口返回 EBUSY 通常是被主机 ModemManager 占用：`sudo systemctl stop ModemManager`（用毕再 `start`）；
- 主机同时连接多台 `19d2` 设备时，adb 判断可能落到其它设备：只保留目标设备，或 `--port` + `--force`；
- 脚本报“无串口、无 0534”时：B01–B03 可先在原厂网页用 `SET_DEVICE_MODE` 切到 factory（`debug_enable=2`）；B04 需以 `19d2:0534` factory 组合启动；
- 切换超时未确认 `0581` 时，断电重启后重试即可（不写 NV，无残留风险）。

## 相关文档

- 部署教程「启用 ADB」：[docs/deploy.md](../../docs/deploy.md)
- 设备说明（B04 factory 模式）：[docs/device.md](../../docs/device.md)
