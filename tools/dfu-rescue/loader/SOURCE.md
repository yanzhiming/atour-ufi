# 对应源码

## loader / openloader.bin

AGPL-3.0。完整源码见 `src/zx-loader/`、`src/openloader/`（含各自 LICENSE 与构建文件）；上游仓库：

- zx-loader：<https://github.com/zx297520v3-mainline/zx297520v3-loader>
- openloader：<https://github.com/zx297520v3-mainline/openloader>

如需要源码归档或物理介质，可按 `SOURCE-OFFER.md` 索取。

## u-boot.bin

GPL-2.0-or-later。对应源码由上游 U-Boot 2026.01 基线加本地补丁构成：

- 上游：`https://github.com/zx297520v3-mainline/u-boot-mainline.git`
- 基线提交：`ea6aa8e943b9246c5f517ec82237e2cf8fa0b7cc`
- 本地修改：`u-boot-source.patch`（12 个文件，含新增 `drivers/spi/zx_qspi.c`）
- 板级配置：`configs/zx297520v3_defconfig`（已含在补丁中）

重建（使用 aarch64 交叉工具链，前缀按本机安装调整）：

```sh
git clone https://github.com/zx297520v3-mainline/u-boot-mainline.git
cd u-boot-mainline
git checkout ea6aa8e943b9246c5f517ec82237e2cf8fa0b7cc
git apply /path/to/u-boot-source.patch
make zx297520v3_defconfig
make -j"$(nproc)" CROSS_COMPILE=aarch64-linux-gnu-
sha256sum u-boot.bin
```

产物 `u-boot.bin` 的 SHA256 应与 `README.md` 表中一致。`u-boot.env` 是补丁中 `board/zx/zx297520v3/zx297520v3.env` 的构建产物。
