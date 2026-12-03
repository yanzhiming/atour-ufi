<div align="center">

![ATOUR UFI](logo.svg)

# ATOUR UFI

[![Latest Release](https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/badge/release)](https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases)

</div>

ATOUR UFI 是一套面向随身 Wi-Fi 设备的自研本地管理平台与配套工具体系，涵盖设备端管理控制台、本地更新机制、云端激活服务与设备接入工具。管理面运行在设备用户态数据目录，不修改原厂固件分区。

> **声明**：本项目面向 ZTE（中兴微）随身 WiFi，仅提供自研管理后台的部署与自有设备管理能力，不提供任何破解方法；完整声明见 [DISCLAIMER.md](DISCLAIMER.md)。

## 下载

- 设备管理后台的 ARM 全量更新包见 [Releases](https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases)，下载 zip 后用同页 `.sha256` 校验：`sha256sum -c atour-ufi-console-<版本>-arm.zip.sha256`，再在设备管理页「本地更新」上传安装。
- 更新包内每个文件的说明见 [docs/artifacts.md](docs/artifacts.md)。

## 部署

- 部署与更新的完整步骤见 [docs/deploy.md](docs/deploy.md)。
- AI 自动部署：把本仓库交给 AI 助手，以 [docs/ai-deploy.md](docs/ai-deploy.md) 作为指令（提示词）执行。
- 设备分区与存储布局说明见 [docs/device.md](docs/device.md)。

## 工具

- `tools/adb-enable/`：一键启用设备 ADB（B01–B04 通用，USB 直连；运行时生效，重启需重跑）。
- `tools/dfu-rescue/`：下载模式 DFU 救援（loader 三件套与块读写脚本；许可证与源码见 `tools/dfu-rescue/loader/`）。

## 许可证

Copyright (c) 2026 yanzhiming.

本仓库内容采用 [AGPL-3.0](LICENSE)（GNU Affero General Public License v3.0）。`tools/dfu-rescue/loader/` 中的 U-Boot 等第三方组件仍适用其各自许可证，见该目录 `LICENSES/`。

