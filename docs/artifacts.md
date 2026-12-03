# 构建产物与文件说明

发布流水线（「发布版本」按钮）产出的全部文件，以及更新包内每个文件的用途。

## 发布附件（Releases）

| 产物 | 说明 |
| --- | --- |
| `atour-ufi-console-<版本>-arm.zip` | 全量更新包（浏览器「本地更新」上传） |
| `atour-ufi-console-<版本>-arm.zip.sha256` | 更新包 SHA-256 校验文件（`<摘要>  <文件名>`） |

## 更新包（zip）根目录

| 文件/目录 | 说明 |
| --- | --- |
| `UPDATE.json` | 包元数据：`id`（如 `ufi_0_1_26120317`）、`version`、`min_space_kb`（安装所需空间）、`created_at`、`release_sig`（`MANIFEST.md5` 的 ed25519 签名）。激活时由 `activate.sh` 移出 staging 作为验签元数据 |
| `MANIFEST.md5` | 除 `UPDATE.json` 与自身外全部文件的 MD5 清单，激活时逐项校验 |
| `bin/` | 原生程序（ARM 静态二进制） |
| `sbin/` | 部署与运维脚本（`/bin/sh`） |
| `www/` | 管理后台前端（Vue 构建产物） |
| `certs/` | 证书（云端激活服务的根证书） |

完整性校验链：`release_sig`（`UPDATE.json`）→ `verify-release`（公钥编译期内嵌）验证 `MANIFEST.md5` → 清单覆盖包内其余全部文件；zip 本身另有 `.sha256` 附件。

## `bin/` 目录（原生程序）

| 文件 | 说明 |
| --- | --- |
| `atour-ufi-web` | 管理后台主进程：HTTP 服务（80 端口）、登录认证、静态资源托管、API 路由 |
| `atour-ufi-dev` | 设备适配进程：AT 短信、hostapd、LAN/电量读取、诊断、outbox；仅监听受限 UNIX socket（0600），无 TCP 端口 |
| `atour-ufi-agent` | 可选飞书短信推送代理 |
| `switch-release` | 原子切换 release 目录的助手 |
| `pid-match` | 校验进程 PID 与可执行路径是否匹配 |
| `daemon-runner` | 将一次性服务命令脱离 adb shell 进程组的守护化启动器 |
| `verify-release` | 发布签名校验器：用编译期内嵌的 ed25519 公钥校验 `MANIFEST.md5` 的签名 |

## `sbin/` 目录（运维脚本）

| 文件 | 说明 |
| --- | --- |
| `activate.sh` | 校验清单与必需文件后，将 `current` 原子切换到指定版本；`--rollback` 回滚到旧版本 |
| `manage.sh` | 管理服务启停：先启动设备适配（`atour-ufi-dev`），再启动管理面（`atour-ufi-web`）与可选推送代理 |
| `api-launch.sh` | `atour-ufi-web` 启动包装（经 `daemon-runner` 脱离 adb shell 进程组） |
| `dev-launch.sh` | `atour-ufi-dev` 启动包装（创建受限 socket、进程组脱离） |
| `agent-launch.sh` | 飞书推送代理启动包装（日志写入 FOTA 目录） |
| `agent-control.sh` | 飞书推送代理的启用/停用与启停控制，启用状态写入受保护配置 |
| `dhcp-reload.sh` | LAN DHCP 配置写入后重启受管 udhcpd |
| `update-unpack.sh` | 校验并解压浏览器上传的更新包到 `staging/<id>/`（BusyBox 兼容） |
| `update-apply.sh` | 独立激活/回滚执行器，由 `atour-ufi-web` 经 `daemon-runner` 启动（BusyBox 兼容） |
| `cloud-off.sh` | 停用原厂云控/遥测组件（自动备份、幂等、可恢复） |
| `migrate-root.sh` | 旧部署根迁移到 `/mnt/userdata/atour-ufi`（`activate.sh` 检测到旧根时自动调用，凭据与历史版本保留） |

## `www/` 目录

| 文件/目录 | 说明 |
| --- | --- |
| `index.html` | 前端入口页 |
| `assets/` | 构建出的 JS/CSS 资源，页面级按需加载 |
| `favicon.ico`、`favicon.svg` | 站点图标 |
| `privacy-policy.html` | 隐私政策页 |

## `certs/` 目录

| 文件 | 说明 |
| --- | --- |
| `cloud-ca.pem` | DigiCert Global Root G2 根证书，云端激活服务的 TLS 校验；激活时安装为 `$ROOT/cloud-ca.pem` |

## 目录布局说明

- `bin/` 只放可执行程序，`sbin/` 只放脚本，`www/` 为前端，`certs/` 为证书，各自独立分类。

## 发布目录（本地构建）

`make release` 在 `build/` 下同时生成与 zip 布局一致的目录 `atour-ufi-console-<版本>-arm/`，便于 ADB 首次部署时直接推送；目录自带 `UPDATE.json`（字段与 zip 内一致，`min_space_kb` 按各自体积计算），激活时由 `activate.sh` 移出 staging 用于验签。

## 资源占用（实测）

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
