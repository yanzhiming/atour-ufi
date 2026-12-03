# AI 部署指南（给 AI 助手的执行说明）

本文面向 AI 助手：用户把本仓库交给 AI，并要求"部署/升级 UFi Console"时，AI 按本文执行。
你（AI）是操作者：**必须亲自执行的步骤**标注为【AI 必做】，需要人类决策或物理操作的标注为【问用户】。

## 边界（先读）

- 仅适用于使用者**自有**的 ZTE MF936 随身 WiFi（固件 B01/B03/B04）；不提供任何破解方法。
- 破坏性操作（删除旧版本、恢复出厂、停用原厂云控组件）**必须先向用户确认**，不得自行执行。
- 管理密码、令牌等凭据：只能向用户索取；**禁止**写入任何会留存的文件/日志/回复正文，临时文件（权限 0600）用完立即删除。
- 登录连续失败 5 次将锁定 300 秒：**禁止**猜测或反复尝试密码；验证失败一次即停止并询问用户。

## 第 0 步：环境探测【AI 必做】

依次执行只读命令，判定情形后再行动：

```sh
adb devices                                   # 设备是否连接（序列号形如 1234567890ABCDEF）
adb shell id                                  # 是否 root（uid=0）
adb shell "nv get wa_inner_version"           # 固件：BD_MF936V1.0.0B01/B03 或 BD_MF936V1.0.1B04
adb shell "[ -d /mnt/userdata/atour-ufi/current ] && echo installed"
adb shell "[ -d /mnt/userdata/mf936 ] && [ ! -L /mnt/userdata/mf936 ] && echo legacy-root"
adb shell "cut -d' ' -f1 /proc/uptime"        # 开机时长（秒）：刚重启则等待约 60 秒再操作
```

- `installed` → **升级流程**（第 2 步）。
- 未安装且无 `legacy-root` → **首次部署**（第 1 步）。
- 仅 `legacy-root`（旧版本管理根）→ 同样走**首次部署**；激活脚本会自动迁移旧根（数据保留），无需特殊处理。
- `adb devices` 无设备或非 root：B01/B03 检查是否为 `debug` 模式；B04 出厂为 `factory` 模式、ADB 不随开机启用——引导用户按设备手册恢复 ADB 后重试，不要自行尝试未在本文列出的方法。

## 第 1 步：获取发布包【AI 必做】

```sh
# latest 接口 307 重定向到最新 tag 页，从重定向地址提取 tag（已验证无需登录）
TAG=$(curl -s -o /dev/null -w '%{redirect_url}' \
      "https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases/latest" | sed 's|.*/tag/||')
echo "latest tag: $TAG"
# 下载（该 URL 模式支持未登录直接下载，已验证）
curl -sL -o pkg.zip \
  "https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases/download/$TAG/atour-ufi-console-${TAG#console-}-arm.zip"
curl -sL -o pkg.zip.sha256 \
  "https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases/download/$TAG/atour-ufi-console-${TAG#console-}-arm.zip.sha256"
```

- 【AI 必做】`sha256sum -c pkg.zip.sha256` 校验通过后才可部署；失败则重新下载，禁止跳过校验；
- 解压（zip 根目录含 `bin/ sbin/ www/ certs/ MANIFEST.md5 UPDATE.json`），解压后按 activate.sh 要求移除 `UPDATE.json` 再推送到设备。
- 【AI 必做】`sha256sum -c` 校验通过后才可部署；失败则重新下载，禁止跳过校验；
- 解压（zip 根目录含 `bin/ sbin/ www/ certs/ MANIFEST.md5 UPDATE.json`）。

## 第 2 步：升级流程（设备已安装）

1. 【问用户】索取管理密码（用于登录管理接口上传更新包）。
2. 【AI 必做】登录拿会话（密码先转为大写 SHA-256 十六进制；只在命令行内联，不落盘）：

```sh
PW_HASH=$(printf %s '<管理密码>' | sha256sum | cut -d' ' -f1 | tr 'a-f' 'A-F')
TOK=$(curl -s -D - -o /dev/null -H "Origin: http://192.168.0.1" -H 'Content-Type: application/json' \
      --data "{\"password\":\"$PW_HASH\"}" http://192.168.0.1/api/login \
      | tr -d '\r' | awk 'tolower($1)=="x-control-token:"{print $2}')
```

3. 【AI 必做】上传并激活：

```sh
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/octet-stream' \
     --data-binary @<发布包>.zip http://192.168.0.1/api/update/upload
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
     -d '{}' http://192.168.0.1/api/update/apply
# 轮询（每 5 秒）：GET /api/update/status → phase 变为 pending_confirm 即成功
```

激活会自动停服 → 切换版本 → 重启服务 → 健康检查；失败自动回滚旧版本。设备若仍在旧管理根（`/mnt/userdata/mf936`），激活阶段会**自动迁移**到 `/mnt/userdata/atour-ufi`，向用户说明即可。

4. 【问用户】"是否清理旧版本释放空间？"——用户同意才执行 `POST /api/update/confirm`；不同意则保留（可随时页面回滚）。

## 第 3 步：首次部署（ADB）

1. 【AI 必做】生成机器令牌（服务间认证）：`openssl rand -hex 32`；
2. 【AI 必做】推送并激活（设备上服务未运行时无需 stop）：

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

- 旧根设备的说明同第 2 步第 3 条。
- `adb push` 大文件卡死 → 分块传输方案见 [deploy.md](deploy.md)「部署故障排查」；存储写满 → 清理旧版本后重推（activate.sh 的清单校验会兜底揪出损坏文件）。

## 第 4 步：部署验证【AI 必做，逐项执行并报告】

```sh
curl -s http://192.168.0.1/api/capabilities          # version 应等于发布版本
# 登录（同第 2 步）后逐项 GET，全部应为 200：
/api/device/status  /api/authenticator/state  /api/feishu-push  /api/update/status
```

最后向用户输出部署报告：版本号、各验证项结果、遗留事项（待确认清理/未恢复的 ADB 模式等）。

## 第 5 步：救援（仅引导）

DFU 下载模式救援（分区修复）需要用户物理操作（长按电源关机、进入下载模式窗口），AI 只负责：给出行命令（本仓库 `tools/dfu-rescue/`）、解释输出、判断结果。完整流程见 [deploy.md](deploy.md) 方式三。

## 部署报告模板

```
设备：MF936 <固件版本>  连接：ADB/HTTP
操作：<首次部署|升级> <旧版本 -> 新版本>
验证：版本一致 [√/×] 登录 [√/×] 状态接口 [√/×] 验证器 [√/×] 推送代理 [√/×]
遗留：<待确认清理|无>
```
