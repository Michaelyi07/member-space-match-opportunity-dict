# 撮合商机 vs 招商商机 · 对比表（验收标准 3）

> 用途：把两类商机摆在同一表格中，便于架构、数据、研发三方对齐术语；本质区别是**参与方**与**金额可省性**。

| 维度 | 撮合商机（matched，本字典） | 招商商机（attraction，S1-DD-006） |
|---|---|---|
| 业务定位 | 会员与会员之间的供需对接过程 | 平台对潜在客户企业的招商过程 |
| 参与方 | 会员企业 A（需求方） ↔ 会员企业 B（供给方） | 平台（含招商员工） ↔ 潜客企业 |
| 终局目标 | 会员间建立连接 / 达成合作；平台不收对价 | 签订平台租赁合同；首年合同估值为目标 |
| 阶段数 | **5**（demand_published ≤ ai_matched ≤ staff_followup ≤ offline_meeting ≤ deal_recorded） | **7**（含 `lost` 等，详见 S1-DD-006） |
| 阶段可选性 | `ai_matched` 仅当 source=ai_match 时进入；其他来源跳过 | 全 7 阶段顺序推进，不可跳 |
| 金额字段 | `deal_amount_cents`，BIGINT 整数分，**默认 NULL** | `est_first_year_contract_value_cents`，BIGINT 整数分，**必填**（每阶段刷新估值） |
| 金额写入前提 | 仅在**双方确认** `both_confirmed=true` 时可写；`deal_amount_cents IS NOT NULL AND both_confirmed=false` 的行永不存在（fail-closed） | 单方平台估算即可写，无双方确认要求 |
| 金额披露 | **双方书面同意** `disclosure_consent=true` 才披露；默认不披露 | 平台内部按权限披露；不涉及潜客侧披露同意 |
| 结果枚举 | `deal / no_deal / on_hold`（成交 / 未成交 / 搁置） | 包含 `lost` 等更细枚举，详见 S1-DD-006 |
| 满意度 | 双方各评 1–5 整数 | 不涉及（潜客不评分） |
| 唯一性 | 1 个供需条目不重复撮合（同一 entry_id+supply 组合至多一行 active） | 1 个潜客在租户内至多一行 active |
| 编码空间 | `kind=matched` | `kind=attraction` |
| 阶段 SLA | 无（由员工主观推进） | 平台对每阶段设 SLA 与超时告警 |
| 关联对象 | S1-DD-014 供需条目、S3-TRK 匹配记录、S1-DD-004 互动记录 | 潜客企业、招商合同、场地资源、S1-DD-004 互动记录 |

## 术语红线

- **「招商」与「撮合」不作同义词使用**；订单原文专用名词一律逐字——「撮合商机」指本对象，「招商商机」指 S1-DD-006 对象；口头交流或注释都用原文。
- 数据库层面通过 `kind` discriminator + 独立数据表彻底隔离；代码层不允许出现 `matched_or_attraction` 之类的合并查询。
- 「金额可选、披露双方决定」是撮合商机的独有特性，**不得**作为招商商机的占位逻辑复用。

## 集成注意（对接点）

- 报表层查询商机总体指标时必须 `UNION ALL` 两表并按 `kind` 分组，否则成交口径会对不上平台收入。
- 招商商机的「签订租赁合同」终局会流入租金账户；撮合商机的终局仅落 `deal_recorded`。任何试图把撮合商机塞进合同流水的设计都是范畴错误。
