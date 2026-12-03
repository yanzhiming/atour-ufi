# ATOUR UFI

ATOUR UFI 是一套面向随身 Wi-Fi 设备的自研本地管理平台与配套工具体系，涵盖设备端管理控制台、本地更新机制、云端激活服务与设备接入工具。管理面运行在设备用户态数据目录，不修改原厂固件分区。

> **声明**：本项目面向 ZTE（中兴微）MF936 随身 WiFi，仅提供自研管理后台的部署与自有设备管理能力，不提供任何破解方法；完整声明见 [DISCLAIMER.md](DISCLAIMER.md)。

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

部署与更新的完整步骤见 [docs/deploy.md](docs/deploy.md)。也可以把本仓库交给 AI 助手自动部署：以 [docs/ai-deploy.md](docs/ai-deploy.md) 作为指令（提示词）执行。
## 教程

部署与更新的完整步骤见 [docs/deploy.md](docs/deploy.md)。

## AI 部署指令

把本仓库连同下面这段指令一起交给 AI 助手，即可自动完成部署或升级（同款内容见 [docs/ai-deploy.md](docs/ai-deploy.md)，步骤细节与故障排查见 [docs/deploy.md](docs/deploy.md)）：

--- 提示词开始 ---

把本仓库交给 AI 助手时，以本文作为指令执行：将 UFi Console 管理后台部署或升级到用户的随身 WiFi 设备。支持的固件版本系列：B01、B02、B03、B04（同一更新包运行时自动适配，无需按版本区分操作）。先探测后行动，逐项完成"部署后必须验证"清单，最后按模板输出部署报告。

## 必须遵守的红线

- 仅操作用户自有的随身 WiFi 设备（固件 B01、B02、B03、B04）。
- 删除旧版本、恢复出厂、停用原厂云控组件属于破坏性操作：必须先向用户确认，得到同意才执行。
- 管理密码等凭据只能向用户索取；禁止写入任何会留存的文件、日志或回复正文；临时凭据文件（权限 0600）用完立即删除。
- 登录连续失败 5 次将锁定 300 秒：禁止猜测或反复尝试密码，验证失败一次即停止并向用户询问。

## 第一步：探测环境，判定情形

依次执行只读命令，不要在探测前做任何写入：

```sh
adb devices                                   # 设备是否连接
adb shell id                                  # 是否 root（uid=0）
adb shell "nv get wa_inner_version"           # 固件版本（B01/B02/B03/B04 系列），仅作记录，不作为流程门槛
adb shell "[ -d /mnt/userdata/atour-ufi/current ] && echo installed"
adb shell "[ -d /mnt/userdata/mf936 ] && [ ! -L /mnt/userdata/mf936 ] && echo legacy-root"
adb shell "cut -d' ' -f1 /proc/uptime"        # 开机时长（秒）：刚重启则等待约 60 秒再操作
```

- 输出 `installed` → 执行【升级流程】。
- 未安装、无 `legacy-root` → 执行【首次部署】。
- 仅 `legacy-root`（旧版本管理根）→ 同样执行【首次部署】；激活脚本会自动迁移旧根（凭据与数据全保留），向用户说明即可。
- `adb devices` 无设备或非 root：B01/B03 的 `debug` 模式正常启动即带 ADB；B04 出厂为 `factory` 模式、ADB 不随开机启用——引导用户按机型手册恢复 ADB 后重试，不要尝试本文未列出的方法。

## 获取发布包（必须先校验再部署）

```sh
# latest 接口 307 重定向到最新 tag 页，从重定向地址提取 tag（已验证无需登录）
TAG=$(curl -s -o /dev/null -w '%{redirect_url}' \
      "https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases/latest" | sed 's|.*/tag/||')
echo "latest tag: $TAG"
curl -sL -o pkg.zip \
  "https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases/download/$TAG/atour-ufi-console-${TAG#console-}-arm.zip"
curl -sL -o pkg.zip.sha256 \
  "https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases/download/$TAG/atour-ufi-console-${TAG#console-}-arm.zip.sha256"
```

必须执行 `sha256sum -c pkg.zip.sha256`，校验失败就重新下载，禁止跳过校验直接部署。解压后 zip 根目录含 `bin/ sbin/ www/ certs/ MANIFEST.md5 UPDATE.json`；推送到设备前移除 `UPDATE.json`（保持 activate.sh 清单计数校验一致）。

## 升级流程（已安装设备）

1. 向用户索取管理密码。密码先转为大写 SHA-256 十六进制再使用，只在命令行内联，不落盘：

```sh
PW_HASH=$(printf %s '<管理密码>' | sha256sum | cut -d' ' -f1 | tr 'a-f' 'A-F')
TOK=$(curl -s -D - -o /dev/null -H "Origin: http://192.168.0.1" -H 'Content-Type: application/json' \
      --data "{\"password\":\"$PW_HASH\"}" http://192.168.0.1/api/login \
      | tr -d '\r' | awk 'tolower($1)=="x-control-token:"{print $2}')
```

2. 上传并激活：

```sh
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/octet-stream' \
     --data-binary @pkg.zip http://192.168.0.1/api/update/upload
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
     -d '{}' http://192.168.0.1/api/update/apply
# 每 5 秒轮询：GET /api/update/status → phase 变为 pending_confirm 即成功
```

激活会自动停服 → 切换版本 → 重启服务 → 健康检查，失败自动回滚旧版本。设备若仍在旧管理根（`/mnt/userdata/mf936`），激活阶段会自动迁移到 `/mnt/userdata/atour-ufi`（凭据与数据全保留）——向用户说明即可，无需额外操作。

3. 上报"升级成功，是否清理旧版本释放空间？"——用户同意才执行 `POST /api/update/confirm`；不同意则保留。

## 首次部署流程（未安装设备）

```sh
REL=<UPDATE.json 里的 id，如 ufi_0_1_26120401>
adb shell "openssl rand -hex 32 > /mnt/userdata/atour-ufi/api.token"
adb shell "chmod 600 /mnt/userdata/atour-ufi/api.token"
adb shell "mkdir -p /mnt/userdata/atour-ufi/staging/$REL"
adb push <解压后的发布目录>/. "/mnt/userdata/atour-ufi/staging/$REL/"
adb shell "rm -f /mnt/userdata/atour-ufi/staging/$REL/UPDATE.json"
adb shell "sh /mnt/userdata/atour-ufi/staging/$REL/sbin/activate.sh $REL"
adb shell "sh /mnt/userdata/atour-ufi/current/sbin/manage.sh start"
```

- 旧根设备说明同【升级流程】第 2 条。
- `adb push` 大文件卡死、设备存储写满：按 [deploy.md](deploy.md)「部署故障排查」的分块传输与清理方案处理，处理后必须重新执行完整性校验。

## 部署后必须逐项验证

```sh
curl -s http://192.168.0.1/api/capabilities          # version 应等于发布版本
# 登录（同升级流程）后逐项 GET，全部应为 200：
/api/device/status  /api/authenticator/state  /api/feishu-push  /api/update/status
```

全部通过后，按模板向用户输出部署报告：

```
设备：<型号> <固件版本>  连接：ADB/HTTP
操作：<首次部署|升级> <旧版本 -> 新版本>
验证：版本一致 [√/×] 登录 [√/×] 状态接口 [√/×] 验证器 [√/×] 推送代理 [√/×]
遗留：<待确认清理|无>
```

## 救援场景只引导，不代操作

DFU 下载模式救援（分区修复）需要用户物理操作（长按电源关机、捕捉下载模式窗口），AI 只负责给出行命令（本仓库 `tools/dfu-rescue/`）、解释输出、判断结果。完整流程见 [deploy.md](deploy.md) 方式三。

--- 提示词结束 ---
