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

## 资源占用

以下为 B04 设备实测值（约 24 MB 内存、`/mnt/userdata` 24 MiB），随版本迭代会有小幅浮动。

### 常驻内存

| 程序 | 职责 | 常驻内存（RSS） | 线程数 |
| --- | --- | --- | --- |
| `atour-ufi-dev` | 设备适配层：AT 口、SIM 切卡、RTC、NV | 约 1.4 MB | 2 |
| `atour-ufi-web` | 管理面 HTTP 服务（80 端口） | 约 0.36 MB | 1 |
| `atour-ufi-agent` | 短信推送代理（可选，启用飞书推送时运行） | 约 0.44 MB | 1 |
| 合计 | | 约 2.2 MB | 4 |

### 存储占用

| 项 | 占用 |
| --- | --- |
| 更新包 zip | 约 1.7 MB |
| 单版本解压后 | 约 3.8 MB（`bin/` 2.1 MB、`www/` 1.6 MB、`sbin/` 47 KB、`certs/` 2 KB） |
| `bin/atour-ufi-dev` | 1.38 MB |
| `bin/atour-ufi-web` | 362 KB |
| `bin/atour-ufi-agent` | 337 KB |
| 其余工具（`verify-release`、`switch-release`、`pid-match`、`daemon-runner`） | 合计约 115 KB |
| 管理根目录（3 个版本并存 + 日志与配置） | 约 12.1 MB / 24 MiB |
| 推送代理数据目录 `/zfota/atour-ufi-agent` | 约 1.1 MB（日志 4 × 256 KB 轮转 + 短信归档 44 KB） |

更新时需额外可用空间 ≥ 解压体积 + 1 MB；多版本并存会写满用户数据分区，在管理页「确认清理」可释放旧版本。

