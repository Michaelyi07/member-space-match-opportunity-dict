# 匹配类别枚举表（match_kind）

- 工单：S1-DD-016 会员空间平台 · 撮合商机对象字段字典
- 用途：为「撮合商机」与「招商商机」提供不可混用的编码空间（discriminator）。
- 版本：v1.0（2026-12-02）
- 配套文件：`match_kind_enum.xlsx`（本表 xlsx 版）

## 枚举值

| code | 中文名 | 面向对象 | 数据表 | 关联字典 |
|---|---|---|---|---|
| `matched` | 撮合商机 | 会员对企业（member-to-member） | `match_deal` | 本字典（S1-DD-016） |
| `attraction` | 招商商机 | 平台对潜客（platform-to-prospect） | `attraction_deal`（由 S1-DD-006 定义） | S1-DD-006 字段字典 |

## 规则

- 写入时由业务上下文**自动置值**：撮合商机恒为 `matched`，招商商机恒为 `attraction`；客户端不允许显式传参。
- 编码空间不重叠：两个 code 值不共享前缀（matched≠attraction），任何一处 write 路径置错值会在集成测试被自动发现。
- 后续新增类型必须在本表登记 code、中文名、面向对象、数据表四个字段，并同步更新 xlsx 版本。
