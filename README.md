# ATOUR UFI

ATOUR UFI 是一套面向随身 Wi-Fi 设备的自研本地管理平台与运维工具体系（首个完整适配机型为 **ZTE MF936**）：用自研前端、HTTP/TLS 控制服务、设备适配层与本地更新机制替换原厂 GoAhead / goform 管理后台，同时保留原厂启动链、Linux 内核、基带与底层硬件服务（如 `zte_mifi`），不修改原厂固件分区。

本仓库作为 **ATOUR UFI 组织总览入口**，用于说明整体架构、各子仓库职责与快速上手路径。

## 仓库矩阵

| 仓库 | 定位 | 核心内容 | 属性 |
| --- | --- | --- | --- |
| [**ufi-console**](https://cnb.cool/yanzhiming/atour-ufi/ufi-console) | 设备端自研管理控制台（核心主仓） | Vue 3 管理前端（`atour-ufi-ui`）、HTTP/TLS 与本地更新服务（`atour-ufi-web`）、设备适配层（`atour-ufi-dev`）、公共 IPC 协议（`atour-ufi-common`）、飞书短信推送代理（`atour-ufi-agent`）以及发布/激活/本地更新脚本（`scripts/deploy/`） | 产品源码 |
| [**ufi-cloud**](https://cnb.cool/yanzhiming/atour-ufi/ufi-cloud) | 云端官网与激活服务 | 官网站点、设备激活码签发与令牌校验 API、云端管理后台（EdgeOne Pages / Node Functions） | 云端服务 |
| [**ufi-device-toolkit**](https://cnb.cool/yanzhiming/atour-ufi/ufi-device-toolkit) | 设备接入与去云控工具集 | 按**机型 → 固件版本**组织的开 ADB 提权脚本、厂商云控禁用手册、DFU 块级备份/恢复、JFFS2 节点工具与 SIM 卡槽切换脚本 | 工具与手册 |
| [**mf936-reverse-vault**](https://cnb.cool/yanzhiming/atour-ufi/mf936-reverse-vault) | 逆向分析与原厂资产归档 | GoAhead / `zte_mifi` 反汇编与协议证据、原厂闭源二进制、下载模式工具（loader / openloader / U-Boot）、设备 NAND/NV 备份与历史归档 | **严格私有** |

## 整体架构

```text
浏览器（局域网 IP：80 管理面 / 81 短信专页）
  │  HTTP(S) + 会话认证 + 流式本地更新 (/update)
  ▼
atour-ufi-web ───────▶ ufi-cloud (https://ufi.atour.life，激活状态与令牌校验)
  │  UNIX Socket IPC (受限权限，一连接一请求)
  ▼
atour-ufi-dev ───────▶ 厂商底层服务（zte_mifi MMI / /bin/nv / AT 口 / hostapd）
  │
  └── 可选：atour-ufi-agent ──▶ 飞书群自定义机器人（本地 SQLite 归档 + 短信推送）
```

- **仅运行在用户态数据目录**（MF936 为 `/mnt/userdata/mf936`，短信归档与日志使用 `/zfota/atour-ufi-agent`），不刷写内核、rootfs 或基带分区。
- **管理与底层解耦**：网络拨号、射频、看门狗等底层硬件仍由原厂 `zte_mifi` 负责；`atour-ufi` 接管管理 UI、认证、Wi-Fi/LAN/防火墙/APN/SIM/短信/验证器与本地更新。

## 已适配设备与固件

当前同一份 `ufi-console` 发布包跨 B01 / B03 / B04 固件通用（硬件与通道差异由 `atour-ufi-dev` 在运行时自动探测）：

| 机型 | 固件版本 | 设备接入与开 ADB | 管理后台 (`ufi-console`) | 说明 |
| --- | --- | --- | --- | --- |
| ZTE MF936 | `BD_WWMF936V1.0.0B01` | `ufi-device-toolkit`: `devices/zte-mf936/b01-b03/` | 支持 | 正常启动通常直接带 ADB；支持 `AT+ZUSLOT` 切卡 |
| ZTE MF936 | `BD_MF936V1.0.0B03` | `ufi-device-toolkit`: `devices/zte-mf936/b01-b03/` | 支持 | 首个管理面重写基线固件 |
| ZTE MF936 | `BD_MF936V1.0.1B04` | `ufi-device-toolkit`: `devices/zte-mf936/b04/` | 支持 | 需先写 `ro=factory` 后经 `0534 → 0581` 启用 ADB；已实机验收本地更新、云控禁用与开机自启 |
| ZTE MF936 | B02 | `devices/zte-mf936/b01-b03/`（待实测） | 待验证 | 与 B01/B03 布局一致，首次操作前须先只读核对与 `--dry-run` |

## 新设备上线流程

1. **备份与获取 ADB root**
   - 参阅 [`ufi-device-toolkit`](https://cnb.cool/yanzhiming/atour-ufi/ufi-device-toolkit) 中的 `docs/firmware-backup.md` 与 `docs/device-access.md`，先备份再提权。
2. **禁用厂商云控**
   - 参阅 [`ufi-device-toolkit`](https://cnb.cool/yanzhiming/atour-ufi/ufi-device-toolkit) 中的 `docs/cloud-control-disable.md`，注释 `/etc/rc` 云控项并隔离 `/bin/zte_mqtt_sdk`。
3. **首次构建与部署管理后台**
   - 参阅 [`ufi-console`](https://cnb.cool/yanzhiming/atour-ufi/ufi-console) 中的 `scripts/deploy/README.md` 与 `docs/manual/b04-deployment.md`，推送并激活首个 release，配置开机自启。
4. **日常升级与回滚（无需 ADB）**
   - 在 `ufi-console` 中通过 `build-release.py --zip` 或 `pack-update.sh` 生成 `.zip` 更新包；
   - 打开设备管理页 `/update` 直接上传校验并激活，支持启动失败自动回滚、手动回滚以及确认后清理旧版本释放空间。

## 协作与安全边界

- **严禁提交敏感数据**：不得将密码、令牌、IMEI、设备唯一校准/NAND 备份或本机私有路径提交至 `ufi-console`、`ufi-device-toolkit` 或 `ufi-cloud`。
- **原厂资产严格隔离**：原厂闭源二进制（`zte_mifi` 等）与设备备份仅存于私有仓 `mf936-reverse-vault`，不得进入发布包或工具仓。
- **实机验收为准**：源码编译与宿主/QEMU 单元测试通过不代表真机硬件场景已验收；硬件写路径操作必须保留回退手段。

## 官网与联系

- 官网：[ufi.atour.life](https://ufi.atour.life)
- 维护者：SiemYan（`ufi@atour.life`）
