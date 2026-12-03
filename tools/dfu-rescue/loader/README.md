# DFU loader 三件套

用于 ZX297520V3 的 USB 下载模式救援：

- `loader`：主机侧上传器（zx-loader）
- `openloader.bin`：stage1（M0）
- `u-boot.bin`：stage2（U-Boot DFU）

## 文件

| 文件 | 大小（字节） | SHA256 |
| --- | ---: | --- |
| `loader` | 824,440 | `7bb363f598838fd932cf34f1e9a1e237c38259161c6ed3d24bc6295e7c8fd18c` |
| `openloader.bin` | 3,944 | `7d1363f86fb86b3c985ec683c73909904d65c300356957675bb0f208cc7f0e6f` |
| `u-boot.bin` | 429,880 | `33ca05297b92a8d1ce3201695db73c6ac2262445a1f0258ea6f58fc44552ed78` |
| `u-boot.env` | 68 | `430405c6fcc3b7c5ad18fb194ea3b896e258b621af2fdbcf3b5c8e354ee3be08` |

> `u-boot.env` 为编译进 stage2 的 DFU 环境：`bootcmd=dfu 0 mtd spi-nand0`、`dfu_alt_info=node raw 0x58C0000 0x20000`。  
> `enter_dfu.py` 上传前会校验前三个文件的 SHA256。

## 源码仓库

| 组件 | 本仓库 | 上游 |
| --- | --- | --- |
| loader | `src/zx-loader/` | [zx297520v3-loader](https://github.com/zx297520v3-mainline/zx297520v3-loader) |
| openloader | `src/openloader/` | [openloader](https://github.com/zx297520v3-mainline/openloader) |
| U-Boot | `u-boot-source.patch`、`SOURCE.md` | [u-boot-mainline](https://github.com/zx297520v3-mainline/u-boot-mainline) |

`u-boot.bin` 的基线提交、补丁应用与重建命令见 `SOURCE.md`。

## 许可证

| 文件 | 许可证 |
| --- | --- |
| `loader`、`openloader.bin` | AGPL-3.0，全文见 `LICENSE-AGPL-3.0` |
| `u-boot.bin` | GPL-2.0-or-later，全文见 `LICENSE-GPL-2.0` |
| U-Boot 第三方组件 | BSD/MIT/OFL 等，见 `LICENSES/u-boot/` |

源码归档与书面要约见 `SOURCE-OFFER.md`。

## 安全启动绕过（`-e`）

> **仅限自有熔断设备救砖。** 只有 stage2 被安全启动拒绝、标准流程无法进入 DFU 时才使用；普通救援不要加此参数。

在上一级目录 `tools/dfu-rescue/` 下运行：

```sh
sudo ./enter_dfu.py        # 普通救援
sudo ./enter_dfu.py --e    # 熔断设备救砖（高风险，仅限自有设备）
```

`--e` 会在上传前打印风险警告。

## 相关文档

- 完整救援流程：[docs/deploy.md](../../../docs/deploy.md)「方式三」
- U-Boot 源码重建：[SOURCE.md](SOURCE.md)
- 源码书面要约：[SOURCE-OFFER.md](SOURCE-OFFER.md)
