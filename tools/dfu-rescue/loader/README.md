# DFU loader 三件套（stage1/stage2 与上传器）

许可证：`loader`/`openloader.bin` 为 AGPL-3.0（全文见 `LICENSE-AGPL-3.0`，源码见 `src/zx-loader/`、`src/openloader/`），`u-boot.bin` 为 GPL-2.0-or-later（全文见 `LICENSE-GPL-2.0`，源码重建见 `SOURCE.md`）。U-Boot 自带的第三方许可证（BSD/MIT/OFL 等）见 `LICENSES/u-boot/`。源码归档与书面要约见 `SOURCE-OFFER.md`。

`loader` 还提供 `-e`：安全启动绕过路径，仅在设备已熔断且 stage2 被安全启动拒绝时由 `enter_dfu.py --e` 用于自有设备救砖；普通救援不要使用。

| 文件 | 大小 | SHA256 |
| --- | --- | --- |
| `loader` | 824440 | `7bb363f598838fd932cf34f1e9a1e237c38259161c6ed3d24bc6295e7c8fd18c` |
| `openloader.bin` | 3944 | `7d1363f86fb86b3c985ec683c73909904d65c300356957675bb0f208cc7f0e6f` |
| `u-boot.bin` | 429880 | `33ca05297b92a8d1ce3201695db73c6ac2262445a1f0258ea6f58fc44552ed78` |
| `u-boot.env` | 68 | `430405c6fcc3b7c5ad18fb194ea3b896e258b621af2fdbcf3b5c8e354ee3be08` |

`u-boot.env` 为编译进 stage2 的 DFU 环境：`bootcmd=dfu 0 mtd spi-nand0`、`dfu_alt_info=node raw 0x58C0000 0x20000`。`enter_dfu.py` 上传前会校验前三个文件的 SHA256。
