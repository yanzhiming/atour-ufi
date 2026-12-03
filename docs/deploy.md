# 部署与更新教程

更新包在 [Releases](https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases) 下载，文件说明与完整性校验见仓库首页 README 的「下载」章节。

## 准备

- 连接设备：USB 线（ECM 网卡方式，主机会自动取得 192.168.0.2）或 Wi-Fi；
- 浏览器打开管理地址 `http://192.168.0.1`；出厂默认管理密码为 `admin`，首次登录后请立即在「系统设置 → 修改密码」中修改；
- 更新会重启设备管理服务，期间本后台与设备网络中断约 1–2 分钟，请保持供电稳定。

## 方式一：首次部署（ADB）

适用于设备尚未安装管理后台、或需要救援的场景。

### 1.1 启用 ADB

B01–B03 的 `debug` 模式正常启动即带 ADB，可用 `adb devices` 确认后跳过本节；B04 出厂为 `factory` 模式，ADB 不随开机启用，需在每次开机后重新切换 USB 配置。仓库自带一键脚本（`tools/adb-enable/`），B01–B04 通用，无需区分固件：

| 文件 | 作用 |
| --- | --- |
| `enable_adb.py` | 主机侧一键启用：优先找 AT 串口（B01–B03），没有则回退 `19d2:0534` libusb 通道（B04）；写入设备脚本 → 回读校验 → 执行 → 等待 `19d2:0581` 枚举与 adb 在线 |
| `device_usb_dbg.sh` | 设备侧切换脚本（由主机脚本自动推送）：自动探测固件 gadget 路径，按固件能力启用 ECM 并接入 `br0`，最后启动 `adbd` |
| `atlib.py` | 公共库：AT 串口 / USB 通道 |

主机依赖：`python3`、`adb`、sudo/root 权限；B04 的 USB 通道另需 pyusb（`python3 -m pip install --user pyusb`）。

```sh
cd tools/adb-enable
sudo ./enable_adb.py      # 自动选择通道；切换时 USB 会短暂断开，属正常现象
adb devices               # 出现 19d2:0581 设备且状态为 device 即成功
```

常用参数：`--dry-run` 只写入并回读校验、不执行切换；`--port /dev/ttyUSB3` 显式指定串口；`--usb-only` / `--serial-only` 强制单一通道。注意：

- 切换是运行时覆盖、不写 NV：**设备重启后需重新执行**；
- 串口返回 EBUSY 通常是被主机 ModemManager 占用：`sudo systemctl stop ModemManager`（用毕再 `start`）；
- 固件支持 ECM 时切换后会新增 USB 网卡 `usblan0` 并加入 `br0`，主机经设备 DHCP 取得 `192.168.0.2`，可直接打开 `http://192.168.0.1`；不支持则自动回退为 `adb,serial,diag`；
- 脚本报“无串口、无 0534”时：B01–B03 可先在原厂网页用 `SET_DEVICE_MODE` 切到 factory（`debug_enable=2`）；B04 需先使其以 `19d2:0534` factory 组合启动。切换超时未确认到 0581 时，断电重启后重试即可（不写 NV，无残留风险）。

### 1.2 部署发布包

前提：已下载 Releases 页的更新包 zip 并本地校验：`sha256sum -c atour-ufi-console-<版本>-arm.zip.sha256`，解压得到发布目录。

部署命令（在发布目录所在主机执行）：

```sh
REL=ufi_0_1_26120402        # 以发布包内 UPDATE.json 的 id 为准
adb shell "sh /mnt/userdata/atour-ufi/current/sbin/manage.sh stop"   # 已在运行时先停服
adb shell "mkdir -p /mnt/userdata/atour-ufi/staging/$REL"
adb push <解压后的发布目录>/. "/mnt/userdata/atour-ufi/staging/$REL/"
adb shell "sh /mnt/userdata/atour-ufi/staging/$REL/sbin/activate.sh $REL"
adb shell "sh /mnt/userdata/atour-ufi/current/sbin/manage.sh start"
```

| 步骤 | 说明 |
| --- | --- |
| `activate.sh` | 校验发布签名、清单与必需文件后，将目录原子切换为当前版本；只激活，不启动进程 |
| `manage.sh start` | 先启动设备适配服务并等待就绪，再启动管理服务与可选推送代理；需从 ADB 持久通道执行，断开即退出进程组的普通 shell 不行 |
| 机器令牌 | 首次启动前在 `/mnt/userdata/atour-ufi/api.token` 放置 64 位十六进制令牌（普通文件、权限 0600），用于本机服务间认证 |
| 首次登录 | 浏览器打开 `http://192.168.0.1`，用出厂默认密码登录并立即修改 |
| 开机自启 | 设备重启后由 `/etc/rc` 中的自启钩子拉起服务（在 `goahead` 启动点之后后台执行：等待管理地址就绪 → `manage.sh start` 重试数次 → `dnsmasq` 兜底）。新设备需在 `/etc/rc` 中安装该钩子：修改前先备份原 rc（remount rw → cp 备份 → 追加钩子 → sync → remount ro），插入点必须在 `goahead &` 之后 |

后续升级请使用方式二，无需再碰 ADB。

## 方式二：浏览器本地更新（日常升级）

适用于已安装管理后台的设备。前提：能登录管理页，已下载更新包 zip。

1. 登录管理后台，进入「本地更新」页；
2. 选择下载好的 `.zip` 更新包上传（单包 ≤ 16 MB），等待校验完成；
3. 点「激活」：自动停服 → 切换版本 → 重启 → 健康检查；健康检查失败会自动回滚到旧版本；
4. 激活成功后页面出现「待确认」横幅：确认功能正常后点「确认清理」删除所有旧版本释放空间；期间如发现异常可一键回滚，无需 ADB。

## 方式三（救援级）：下载模式 DFU / U-Boot 块修复

适用于 ADB 与管理页都不可用的情况（设备配置数据损坏等变砖救援）。这是**最后手段**。

### 3.1 工具与前提

脚本与 loader 三件套**已随本仓库分发**（`tools/dfu-rescue/`），无需另找：

| 文件 | 作用 |
| --- | --- |
| `enter_dfu.py` | 一键进入 DFU：等待 `19d2:0256` 冷启动窗口 → SHA256 校验 loader → 上传 → 等待 `1337:0042` 枚举（非 root 自动加 sudo） |
| `dfu_block.py` | DFU 块读写：`list` / `read` / `write`（写入自带回读 SHA256 比对） |
| `atlib.py` | 上述脚本的公共库 |
| `loader/` | loader 三件套（AGPLv3 / GPLv2+ 自建开源组件）+ DFU 环境；哈希、许可证与源码见 `loader/README.md`、`loader/SOURCE.md` |

主机依赖：`python3`、`dfu-util`（`dfu_block.py` 调用它，缺失时脚本会明确报错）、sudo/root 权限。

**当前能力边界（务必先读）**：U-Boot 的 DFU 挂载点 `node` 只覆盖 flash `0x58C0000` 起的 **128 KiB 单块**（写入文件必须恰好 `0x20000` 字节）。它用于修复该块内的配置数据，**不是全分区刷写器**；整分区恢复需按块循环或重建 U-Boot 环境（DFU 挂载点布局编译在 loader 的环境段内，修改后需重新构建并上传 loader），属进阶操作。

### 3.2 块镜像从哪来

要写入的 `.bin`（128 KiB）有三种来源，按场景选择：

1. **救援前的自动备份（推荐路径）**：先执行下文第 2 步的 `read` 把当前块读出存档——它本身就是一份可写回的镜像。任何写入动作之前，手上必须有这份备份；
2. **基于备份修改（进阶）**：在备份块上修改配置内容，需要 JFFS2 节点级的工具与知识——扫描节点布局、按节点格式（inode 数据节点，节点 CRC 覆盖头部）构造替换节点，并把空白区按 padding 节点填充到块尾后拼出新块。同配置往往存在主备两份，必须同步修改保持一致；
3. **同型号设备的已验证备份块**：仅限同型号、同分区布局，且来源设备与目标设备配置一致的块——禁止跨设备盲写（块内可能含设备唯一数据，且布局差异会直接损坏配置区）。

### 3.3 操作流程

```sh
cd tools/dfu-rescue

# 1. 设备彻底关机（长按电源约 10 秒）后重新上电，脚本自动抓窗口并上传 loader
sudo ./enter_dfu.py

# 2. 确认挂载点，读出当前块留作备份（写前必做）
./dfu_block.py list
./dfu_block.py read --out block-backup-<日期>.bin

# 3. 写入准备好的块镜像（脚本自动回读 SHA256 比对，不一致会报错）
./dfu_block.py write --in <块镜像>.bin --yes

# 4. 冷启动设备，按预期效果验证（例如 B04 应枚举 factory 态 19d2:0534）
```

仅当设备已熔断且标准流程无法进入 DFU（stage2 被安全启动拒绝）时，才使用 `sudo ./enter_dfu.py --e`。该路径含安全启动绕过，仅限自有设备救砖，普通救援不要使用；执行前请确认已理解风险。

### 3.4 约束与风险

- 写错块或镜像内容有误会导致设备无法启动；**写入前手上必须有可校验的备份**（本块 read 存档，或写入前用设备侧 `dd` 对分区做的整片备份并记录摘要）；
- 镜像必须与目标设备分区布局一致；禁止把一台设备的镜像盲写到另一台；
- 唯一设备上不得演练此流程；进阶的 JFFS2 节点修改须自行掌握校验规则（节点 CRC 覆盖范围、主备两份一致性、padding 节点填充）后进行。

## 可选：停用原厂云控/遥测组件

原厂固件自带云控/遥测进程（设备管理、遥测日志、MQTT 云连接等）。管理后台部署后这些组件仍会按原厂启动链运行，如需停用，执行发布包自带的一键脚本（自动备份、幂等、重复执行安全）：

```sh
adb shell "sh /mnt/userdata/atour-ufi/current/sbin/cloud-off.sh"
```

脚本会备份 `/etc/rc` 与相关二进制到 `/mnt/userdata/atour-ufi/config/`，注释云控组件的开机启动行，并移除 MQTT 组件的可执行位（厂商守护进程会在运行期重新拉起它）。回退：按 `config/` 下的备份恢复后重启即可。

## 版本回滚

- **页面回滚**：新版本处于「待确认」期间，在「本地更新」页一键回滚；
- **ADB 回滚**：`manage.sh stop` → `activate.sh --rollback <旧release_id>` → `manage.sh start`（不改动开机自启配置）。

## 部署故障排查（实战踩坑）

### ADB push 大文件卡死

**症状**：`adb push` 单个大文件（如 `bin/atour-ufi-dev`，约 1.4 MB）长时间无进度直至超时，小文件推送正常；设备端 `adb shell` 通道始终正常。

**原因**：USB bulk 传输瞬时停滞，与链路状态有关，间歇性出现。

**处置**（按顺序尝试）：

1. 直接重试（停滞常为瞬态，过一会再推往往就成功）；
2. 主机重启 ADB 服务栈后重试：`adb kill-server && adb start-server`；
3. **分块传输**（确定性绕过）：主机切分 → 逐块推送（中断可直接重跑）→ 设备拼接 → MD5 校验：

```sh
# 主机
cd <发布目录>/bin
split -b 256K atour-ufi-dev dev-chunk-
md5sum atour-ufi-dev
# 逐块推送；中断时重跑该循环（已存在的分片会被覆盖）
for c in dev-chunk-*; do adb push "$c" "/mnt/userdata/atour-ufi/staging/<REL>/bin/$c"; done

# 设备（adb shell）
cd /mnt/userdata/atour-ufi/staging/<REL>/bin
cat dev-chunk-* > atour-ufi-dev && md5sum atour-ufi-dev   # 必须与主机一致
rm dev-chunk-*                                            # 校验通过后再删，否则 activate.sh 文件计数校验会失败
```

> 注意：拼接产物与分片必须在校验通过后删除——staging 里多出任何非清单文件都会导致 `activate.sh` 的完整性校验失败。

### 设备存储写满（No space left on device）

**症状**：`adb push` 报告成功但文件实际被写坏（静默截断）；后续 `activate.sh` 报 `release integrity check failed`；拼接大文件时报 `No space left on device`。

**原因**：`/mnt/userdata` 分区仅 24 MB，多个历史版本（每版约 3.8 MB）并存极易写满。磁盘满时写入不报错但数据损坏，隐蔽性高。

**处置**：

1. 查看空间：`adb shell "df /mnt/userdata"`；
2. 清理旧版本释放空间（保留 `current` 指向的运行版本与最近一个可回退版本）：

```sh
adb shell "rm -rf /mnt/userdata/atour-ufi/releases/<旧release_id>"
```

3. 磁盘满期间推送过的文件**一律视为可疑**：重推后再执行激活（`activate.sh` 的 MANIFEST.md5 逐文件校验会揪出所有损坏项，按报错文件名补推即可）；
4. 校验通过后如报"文件计数不符"（`files != listed`），检查 staging 目录是否混入了非清单文件（如 zip 包本体、分片残留），删除后重试。

## 注意事项

- 同一更新包适用于设备固件 B01 / B02 / B03 / B04，运行时自动探测硬件差异，无需区分下载；
- 恢复出厂会清除管理密码、验证器、飞书推送配置等本地数据，云端激活需重新完成；
- 管理面仅监听局域网地址；`ufi.atour.life` 为云端激活服务域名，设备不写本地 hosts 映射。
