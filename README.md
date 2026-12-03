# ATOUR UFI

ATOUR UFI 是一套面向随身 Wi-Fi 设备的自研本地管理平台与配套工具体系，涵盖设备端管理控制台、本地更新机制、云端激活服务与设备接入工具。管理面运行在设备用户态数据目录，不修改原厂固件分区。

> **声明**：本项目面向 ZTE（中兴微）随身 WiFi，仅提供自研管理后台的部署与自有设备管理能力，不提供任何破解方法；完整声明见 [DISCLAIMER.md](DISCLAIMER.md)。

## 下载

设备管理后台（UFi Console）的 ARM 全量更新包由本仓库的 CNB 流水线构建并发布：在分支详情页点「发布版本」按钮并输入版本号触发构建，产物与 tag 均使用该版本号，见 [Releases](https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases)：

| 文件 | 用途 |
| --- | --- |
| `atour-ufi-console-<版本>-arm.zip` | 全量更新包（浏览器上传安装） |
| `atour-ufi-console-<版本>-arm.zip.sha256` | 完整性校验文件 |

下载后建议本地校验完整性：

```sh
sha256sum -c atour-ufi-console-<版本>-arm.zip.sha256
```

更新包内每个文件的说明见 [docs/artifacts.md](docs/artifacts.md)。

## 教程

部署与更新的完整步骤见 [docs/deploy.md](docs/deploy.md)。
AI 自动部署：把本仓库交给 AI 助手，以 [docs/ai-deploy.md](docs/ai-deploy.md) 作为指令（提示词）执行。
设备分区与存储布局说明见 [docs/device.md](docs/device.md)。

