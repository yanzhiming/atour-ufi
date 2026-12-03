# 设备与分区说明

本项目面向的设备为中兴微（ZTE）出品的随身 WiFi，主控为厂商自研 SoC，搭载 **128 MiB NAND闪存**（擦除块 128 KiB），内核为厂商定制版 Linux。不同固件批次的分区命名与大小可能略有差异，以设备上 `cat /proc/mtd` 实测为准；下表为一次实测的完整布局。

## 分区表（实测）

| 分区 | 大小 | 名称 | 挂载点 | 读写 | 用途 |
| --- | --- | --- | --- | --- | --- |
| mtd0 | 128 KiB | zloader | — | 只读 | 一级引导程序；冷启动后约 7 秒的下载模式窗口由它提供 |
| mtd1 | 1 MiB | uboot | — | 只读 | U-Boot 引导（含分区读写、镜像加载等救援能力） |
| mtd2 | 1 MiB | uboot-mirr | — | 只读 | U-Boot 备份镜像（主备双份，主损坏时接管） |
| mtd3 | 2 MiB | nvrofs | /mnt/nvrofs | 只读 | NV 配置存储：主/备/出厂三份配置镜像，设备的全部配置键值（Wi-Fi、LAN、管理密码散列等）都在这里，`nv get/set` 操作的就是它 |
| mtd4 | 8 MiB | imagefs | /mnt/imagefs | 只读 | 固件升级与恢复镜像区：恢复镜像、FOTA 标志、NV 全量备份镜像及哈希 |
| mtd5 | 48 MiB | rootfs | / | 只读 | 只读根文件系统：厂商全部用户态程序与脚本、`/etc/rc` 开机脚本、原厂 Web 服务 |
| mtd6 | 8 MiB | resource | /mnt/resource | 只读 | 出厂资源：开机 LOGO、充电/低电/升级中等状态图、LCD 信息、内置虚拟光驱镜像 |
| mtd7 | 24 MiB | userdata | /mnt/userdata | **可写** | 用户数据分区——也是**自研管理后台的唯一部署根**（版本目录、`current` 链接、机器令牌、激活令牌、验证器保险库等） |
| mtd8 | 2 MiB | yaffs | /mnt/yaffs | 可写 | 无线芯片用户配置 |
| mtd9 | 33 MiB | zterw | /zfota | **可写** | 厂商读写区（FOTA 下载与日志）；自研短信推送代理的数据与 SQLite 短信归档也存放在此 |

另有内存盘 `/tmp`（tmpfs，断电即空），运行时套接字与临时日志放这里。

## 启动链

zloader → U-Boot（主/备）→ 内核 → `/etc/rc`：先拉起厂商守护进程与原厂 Web 服务，随后执行自研管理后台的自启钩子（等待管理地址就绪 → 启动管理服务，失败自动重试）。

## 自研管理后台的落点

- **`/mnt/userdata`（userdata，24 MiB）**：整个管理后台的部署根——`current` 指向运行版本、历史版本、机器令牌、云端激活令牌、验证器保险库。这是设备上唯一长期可写的数据分区，空间有限：多版本并存会写满，清理方法见 [deploy.md](deploy.md)「部署故障排查」。
- **`/zfota`（zterw，33 MiB）**：短信推送代理的数据目录与 SQLite 短信归档，空间宽裕。
- 管理根历史路径为 `/mnt/userdata/mf936` 的设备升级时会**自动迁移**到 `/mnt/userdata/atour-ufi`（旧路径保留兼容符号链接），详见 [deploy.md](deploy.md)。

## 只读分区的修改方式

rootfs 为只读 jffs2：修改其中文件（如 `/etc/rc`）需要 `mount -o remount,rw /`，完成后再 `sync` 并 `remount ro`；修改前必须备份原文件。恢复出厂（厂商语义）只重置 NV 配置内容，**不会**动 rootfs、userdata 与 zfota 里的数据。

## 声明

以上分区表与行为描述来自**某一台具体设备的实测**（单一时点、单一固件批次），不代表所有机型：不同生产批次、不同固件版本的分区命名、大小与布局可能存在差异。对设备做任何写入操作前，请以目标设备上 `cat /proc/mtd`、`mount` 与 `df` 的实测输出为准，并先行完成可校验的备份。
