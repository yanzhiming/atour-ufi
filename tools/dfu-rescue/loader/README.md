# DFU loader 三件套（stage1/stage2 与上传器）

来源与构建方式见工具集仓库 `docs/loader-tools.md`
（https://cnb.cool/yanzhiming/atour-ufi/ufi-device-toolkit）；许可证：`loader`/`openloader.bin`
为 AGPLv3，`u-boot.bin` 为 GPLv2+（均为本项目自建的开源组件，非原厂闭源二进制）。

| 文件 | 大小 | SHA256 |
| --- | --- | --- |
| `loader` | 824440 | `7bb363f598838fd932cf34f1e9a1e237c38259161c6ed3d24bc6295e7c8fd18c` |
| `openloader.bin` | 3944 | `7d1363f86fb86b3c985ec683c73909904d65c300356957675bb0f208cc7f0e6f` |
| `u-boot.bin` | 429880 | `33ca05297b92a8d1ce3201695db73c6ac2262445a1f0258ea6f58fc44552ed78` |
| `u-boot.env` | 100 | 编译进 stage2 的 DFU 环境（`node raw 0x58C0000 0x20000`） |

`enter_dfu.py` 上传前会校验前三个文件的 SHA256。
