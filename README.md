# ATOUR UFI

ATOUR UFI 是一套面向随身 Wi-Fi 设备的自研本地管理平台与配套工具体系，涵盖设备端管理控制台、本地更新机制、云端激活服务与设备接入工具。管理面运行在设备用户态数据目录，不修改原厂固件分区。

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

## 部署与更新教程

### 准备

- 连接设备：USB 线（ECM 网卡方式，主机会自动取得 192.168.0.2）或 Wi-Fi；
- 浏览器打开管理地址 `http://192.168.0.1`；出厂默认管理密码为 `admin`，首次登录后请立即在「系统设置 → 修改密码」中修改；
- 更新会重启设备管理服务，期间本后台与设备网络中断约 1–2 分钟，请保持供电稳定。

### 方式一：浏览器本地更新（日常升级，推荐）

1. 登录管理后台，进入「本地更新」页；
2. 选择下载好的 `.zip` 更新包上传（单包 ≤ 16 MB），等待校验完成；
3. 点「激活」：自动停服 → 切换版本 → 重启 → 健康检查；健康检查失败会自动回滚到旧版本；
4. 激活成功后页面出现「待确认」横幅：确认功能正常后点「确认清理」删除所有旧版本释放空间；期间如发现异常可一键回滚，无需 ADB。

### 方式二：首次部署（ADB）

适用于设备尚未安装管理后台、或需要救援的场景。前提：设备已开启 ADB（root），主机已安装 `adb`。

```sh
REL=ufi_0_1_26120317        # 以发布包内 UPDATE.json 的 id 为准
adb shell "mkdir -p /mnt/userdata/mf936/staging/$REL"
adb push <解压后的发布目录>/. "/mnt/userdata/mf936/staging/$REL/"
adb shell "sh /mnt/userdata/mf936/staging/$REL/bin/activate.sh $REL"
adb shell "sh /mnt/userdata/mf936/current/bin/manage.sh start"
```

| 步骤 | 说明 |
| --- | --- |
| `activate.sh` | 校验清单与必需文件后，将目录原子切换为当前版本；只激活，不启动进程 |
| `manage.sh start` | 先启动设备适配服务并等待就绪，再启动管理服务与可选推送代理；需从 ADB 持久通道执行 |
| 机器令牌 | 首次启动前在 `/mnt/userdata/mf936/api.token` 放置 64 位十六进制令牌（普通文件、权限 0600），用于本机服务间认证 |
| 首次登录 | 浏览器打开 `http://192.168.0.1`，用出厂默认密码登录并立即修改 |

### 方式三（救援级）：下载模式 DFU / U-Boot 分区写

适用于 ADB 与管理页都不可用的情况（分区数据损坏等变砖救援）。这是**最后手段**，使用前必须已按工具集手册完成原厂分区备份（工具集 `docs/firmware-backup.md`）。脚本与 loader 三件套已随本仓库分发（`tools/dfu-rescue/`，主机需自备 `python3`、`dfu-util` 与 `sudo`）：

```sh
cd tools/dfu-rescue

# 1. 设备彻底关机（长按电源约 10 秒）后：等待 0256 窗口 → 校验并上传 loader → 等待 DFU 枚举
sudo ./enter_dfu.py

# 2. 确认 node alt（0x58C0000 + 0x20000），读出当前块留作备份
./dfu_block.py list
./dfu_block.py read  --out block-backup-<日期>.bin

# 3. 写入修复块（脚本自带回读比对），完成后重启设备
./dfu_block.py write --in  <修复块镜像>.bin
```

约束与风险：

- 写错分区或地址会导致设备无法启动；写入前必须存在可校验的原厂分区备份；
- 当前 `node` alt 只覆盖 `0x58C0000 + 0x20000` 单块窗口，整分区恢复需按块循环或重建 U-Boot 环境（loader 来源与重建方式见 `tools/dfu-rescue/loader/README.md`）；
- 镜像必须与目标设备分区布局一致，禁止把一台设备的镜像盲写到另一台；唯一设备上不得演练此流程。

### 可选：停用原厂云控/遥测组件

原厂固件自带云控/遥测进程（设备管理、遥测日志、MQTT 云连接等）。管理后台部署后这些组件仍会按原厂启动链运行，如需停用，执行发布包自带的一键脚本（自动备份、幂等、重复执行安全）：

```sh
adb shell "sh /mnt/userdata/mf936/current/bin/cloud-off.sh"
```

脚本会备份 `/etc/rc` 与相关二进制到 `/mnt/userdata/mf936/config/`，注释云控组件的开机启动行，并移除 MQTT 组件的可执行位（厂商守护进程会在运行期重新拉起它）。回退：按 `config/` 下的备份恢复后重启即可。

### 版本回滚

- **页面回滚**：新版本处于「待确认」期间，在「本地更新」页一键回滚；
- **ADB 回滚**：`manage.sh stop` → `activate.sh --rollback <旧release_id>` → `manage.sh start`（不改动开机自启配置）。

### 注意事项

- 同一更新包适用于设备固件 B01 / B03 / B04，运行时自动探测硬件差异，无需区分下载；
- 恢复出厂会清除管理密码、验证器、飞书推送配置等本地数据，云端激活需重新完成；
- 管理面仅监听局域网地址；`ufi.atour.life` 为云端激活服务域名，设备不写本地 hosts 映射。
