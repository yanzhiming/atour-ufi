# ATOUR UFI

ATOUR UFI 是一套面向随身 Wi-Fi 设备的自研本地管理平台与配套工具体系，涵盖设备端管理控制台、本地更新机制、云端激活服务与设备接入工具。管理面运行在设备用户态数据目录，不修改原厂固件分区。

## 发布 UFI Console（CNB 云构建）

私有源码仓 [`yanzhiming/atour-ufi/ufi-console`](https://cnb.cool/yanzhiming/atour-ufi/ufi-console) 的 ARM 全量更新包由本仓库的 CNB 流水线（`.cnb.yml`）自动构建并发布：

- **流水线**：克隆私有仓 → 重建 `build-artifacts/`（zig 0.13.0 + 3 份 mbedTLS 3.6.2 配置）→ 前端测试 + 宿主回归（web/dev 两层）→ `make release` → 在本仓库创建 Release（tag `console-<版本>`）并上传 `atour-ufi-console-<版本>-arm.zip` 与 `.sha256`。
- **触发**：推送本仓库自动触发；日常发版在本仓库网页「云原生构建」手动触发。构建号由流水线序号派生，与本地 `.build-seq` 互不冲突。
- **克隆凭据**：私有密钥仓 `yanzhiming/atour-ufi/token`（`git.yml` 提供 `Token` 变量），经 CNB imports 注入流水线，不落仓库。
- **产物**：[Releases](https://cnb.cool/yanzhiming/atour-ufi/atour-ufi/-/releases)；设备端通过管理页「本地更新」上传 zip 完成升级。
