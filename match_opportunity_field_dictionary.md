# 撮合商机（Matching Opportunity）对象字段字典 · 初稿

- 工单：S1-DD-016 会员空间平台 · 撮合商机对象字段字典
- 对象定义：撮合商机是**会员与会员之间**就供需意向形成的对接过程记录；同一对接过程在字典中至多一行。
- 与「招商商机」的本质区别：撮合商机是**会员对会员**（member-to-member），无平台签约对价；招商商机是**平台对潜客**（platform-to-prospect），全程 7 阶段并以合同估值为终局。二者使用不同 `kind` 编码（见下文对比表），字段不混用；本字典仅覆盖撮合商机。
- 版本：v1.0（2026-12-02）
- 配套文件：`match_opportunity_stage_dictionary.md` / `.xlsx`（5 阶段定义表）、`match_opportunity_field_dictionary.xlsx`（本表 xlsx 版）、`match_kind_enum.md` / `.xlsx`（撮合/招商区分枚举）、`match_vs_attraction_comparison.md`（与招商商机对比表）

## 敏感级定义

| 级别 | 名称 | 含义 |
|---|---|---|
| L1 | 公开级 | 不关联任何个人或企业信息的纯技术字段 |
| L2 | 内部级 | 组织内部可见，不跨组织边界流转 |
| L3 | 受限级 | 仅授权角色可见；详情接口裁剪或掩码返回，导出文件脱敏，列表接口不返回 |
| L4 | 严格级 | 金额等最敏感字段，默认空值且在双方未确认时拒绝写入；披露须双方另行书面同意（`disclosure_consent=true`） |

## 公共字段（业务表统一继承，平台统一技术约定）

> 以下 8 个字段为平台统一技术约定的公共列，所有业务表继承；软删除语义：`deleted_at IS NULL` 即有效记录。

| 字段名 | 类型 | 长度/格式 | 必填 | 敏感级 | 脱敏规则 | 枚举/字典 | 校验规则 | 数据来源 | 更新频率 |
|---|---|---|---|---|---|---|---|---|---|
| id（主键） | UUID | 36 | 是 | L1 | 无（不脱敏） | 无 | 系统生成，全局唯一 | 系统生成 | 创建后不变 |
| org_id（组织） | UUID | 36 | 是 | L2 | 无（不脱敏） | 引用组织对象 | 必须为当前部署内有效组织 | 系统取当前登录上下文 | 创建后不变 |
| site_id（站点） | UUID | 36 | 是 | L2 | 无（不脱敏） | 引用站点对象 | 必须为当前部署内有效站点 | 登录上下文 | 创建后不变 |
| created_at（创建时间） | TIMESTAMP | 含时区，UTC 存储 | 是 | L2 | 无（不脱敏） | 无 | 系统生成 | 系统生成 | 创建后不变 |
| created_by（创建人） | UUID | 36 | 是 | L2 | 无（不脱敏） | 引用用户对象 | 必须为有效用户 | 系统取当前登录人 | 创建后不变 |
| updated_at（更新时间） | TIMESTAMP | 含时区，UTC 存储 | 是 | L2 | 无（不脱敏） | 无 | 系统生成 | 系统生成 | 每次更新刷新 |
| deleted_at（软删除时间） | TIMESTAMP | 含时区，UTC 存储 | 否 | L2 | 无（不脱敏） | 无 | 非空即视为已删除，查询默认过滤 | 系统生成 | 删除时写入一次 |
| kind（商机类别） | VARCHAR | 16 | 是 | L1 | 无（不脱敏） | 枚举：`matched`（撮合）、`attraction`（招商） | 本字典对应行恒为 `matched`；编码空间见《匹配类别枚举表》 | 系统按写入路径自动置值 | 创建后不变 |

## 业务字段（撮合商机专属）

> 下表列序即字段在 `match_deal` 表中的逻辑顺序；金额以「分」为最小单位存整数；标注「条件必填」的字段在指定阶段或事件触发时变为必填。

| 字段名 | 类型 | 长度/格式 | 必填 | 敏感级 | 脱敏规则 | 枚举/字典 | 校验规则 | 数据来源 | 更新频率 |
|---|---|---|---|---|---|---|---|---|---|
| demand_org_id（需求方企业） | UUID | 36 | 是 | L2 | 无（企业 ID 不属个人敏感信息） | 引用企业对象字段字典（对接点见 README） | 必须为当前组织内有效会员企业；与 `supply_org_id` 不得相同 | 表单选择 / 系统按发布工单带出 | 创建后不变 |
| supply_org_id（供给方企业） | UUID | 36 | 是 | L2 | 无（企业 ID 不属个人敏感信息） | 引用企业对象字段字典 | 必须为当前组织内有效会员企业；与 `demand_org_id` 不得相同 | 表单选择 / 系统按发布工单带出 | 创建后不变 |
| source（来源） | VARCHAR | 16 | 是 | L2 | 无（不脱敏） | 枚举 4 值：`ai_match`（AI 匹配）、`member_initiated`（会员发起）、`referral`（人工引荐）、`event`（活动现场） | 必须为枚举表中的 code；写入后不可改 | 表单选择 / 系统按触发事件自动置值 | 创建后不变 |
| entry_id（关联供需条目） | UUID | 36 | 是 | L2 | 无（不脱敏） | 引用供需条目对象字段字典（对接点 S1-DD-014，见 README） | 必须为同 org 内已发布状态条目；与本商机一一对应 | 系统按供需发布事件写入 | 创建后不变 |
| match_record_id（关联匹配记录） | UUID | 36 | 条件必填（source=`ai_match` 时必填） | L2 | 无（不脱敏） | 引用匹配记录对象字段字典（对接点见 README） | 必须为同 org 内有效匹配记录 | 系统按 AI 匹配事件写入 | 创建后不变 |
| stage（当前阶段） | VARCHAR | 24 | 是 | L2 | 无（不脱敏） | 枚举 5 值：`demand_published`、`ai_matched`、`staff_followup`、`offline_meeting`、`deal_recorded` | 必须按定义顺序迁移；跳步写入被拒绝（见《阶段定义表》每行 entry_condition） | 系统按阶段迁移事件写入 | 每次阶段推进刷新 |
| stage_entered_at_demand_published（需求发布进入时间） | TIMESTAMP | 含时区，UTC 存储 | 是 | L2 | 无（不脱敏） | 无 | 等于 `created_at`；系统按发布事件写入 | 系统按供需发布事件写入 | 创建后不变 |
| stage_entered_at_ai_matched（AI 匹配进入时间） | TIMESTAMP | 含时区，UTC 存储 | 条件必填（stage ≥ `ai_matched` 时必填） | L2 | 无（不脱敏） | 无 | 必须晚于 `stage_entered_at_demand_published`；source=`ai_match` 时必填 | 系统按 AI 匹配事件写入 | 进入该阶段时写入一次 |
| stage_entered_at_staff_followup（员工跟进进入时间） | TIMESTAMP | 含时区，UTC 存储 | 条件必填（stage ≥ `staff_followup` 时必填） | L2 | 无（不脱敏） | 无 | 必须晚于 `stage_entered_at_ai_matched` | 系统按员工接单事件写入 | 进入该阶段时写入一次 |
| stage_entered_at_offline_meeting（线下对接进入时间） | TIMESTAMP | 含时区，UTC 存储 | 条件必填（stage ≥ `offline_meeting` 时必填） | L2 | 无（不脱敏） | 无 | 必须晚于 `stage_entered_at_staff_followup` | 系统按线下约定事件写入 | 进入该阶段时写入一次 |
| stage_entered_at_deal_recorded（成交记录进入时间） | TIMESTAMP | 含时区，UTC 存储 | 条件必填（stage = `deal_recorded` 时必填） | L2 | 无（不脱敏） | 无 | 必须晚于 `stage_entered_at_offline_meeting` | 系统按双方确认事件写入 | 进入该阶段时写入一次 |
| publisher_contact_id（发布联系人，需求方企业侧） | UUID | 36 | 是（demand_published 阶段创建时必填） | L2 | 无（不脱敏） | 引用员工对象字段字典 | 必须为 demand_org_id 企业员工 | 系统按供需发布事件取发布动作发起人 | 创建后不变 |
| owner_contact_id（商机负责人，平台员工侧） | UUID | 36 | 条件必填（stage ≥ `staff_followup` 时必填） | L2 | 无（不脱敏） | 引用员工对象字段字典 | 必须为同 org 内有效员工；与 publisher_contact_id 分别记录、不可混淆（前者是需求方企业发布对接的发起人，后者是平台员工对本商机的跟进负责人） | 员工接单时系统取当前登录员工 | 每次变更负责人刷新 |
| result（结果） | VARCHAR | 16 | 条件必填（stage = `deal_recorded` 或终止流程时必填） | L2 | 无（不脱敏） | 枚举 3 值：`deal`（成交）、`no_deal`（未成交）、`on_hold`（搁置） | 必须为枚举值；`no_deal` 必须配套 `no_deal_reason` | 双方确认或员工终止流程时表单填写 | 仅结果确定时写入 |
| no_deal_reason（未成交原因） | VARCHAR | 500 | 条件必填（result = `no_deal` 时必填） | L2 | 无（不脱敏） | 无 | 长度不超过 500 字；不得含身份证号等更强敏感信息 | 员工表单填写，双方沟通结论 | 结果写入后定稿 |
| deal_amount_cents（成交金额） | BIGINT | 整数（分） | 条件必填（result = `deal` 且双方确认 `both_confirmed=true` 时必填；其他时段**默认留空 NULL**） | **L4** | 本字段双端均未确认前不返回、不导出、不打印；双方确认后仅双方企业及授权角色可见；其余接口一律掩码返回为空 | 无 | **默认 NULL**；写入与更新必须满足 `both_confirmed=true`，否则拒绝写入并落审计 `amount_rejected_unconfirmed`（检查约束见《阶段定义表》deal_recorded 行） | 双方分别在线确认后系统写入 | 仅在双方确认时写入一次，之后锁定不变 |
| both_confirmed（双方确认成交标记） | BOOLEAN | — | 是 | L2 | 无（不脱敏） | 枚举：true / false | 系统置值逻辑：需求方与供给方分别提交同一金额且时间窗口内一致时置 true；任何一方未确认恒为 false | 系统按双方确认事件写入 | 仅在双方均确认时刷新 |
| disclosure_consent（成交金额披露同意标记） | BOOLEAN | — | 是 | L2 | 无（不脱敏） | 枚举：true / false | 默认 false；只有双方另行书面同意后由系统置 true；`deal_amount_cents` 前端实际披露需此字段为 true | 双方提交披露同意书后系统置值 | 双方同意时刷新 |
| demand_satisfaction（需求方满意度） | SMALLINT | 整数 | 条件必填（result 已确定时必填） | L3 | 仅双方及授权角色可见；对外不返回 | 取值范围 1–5 | 必须为 1、2、3、4、5 之一；与 result 同步写入 | 需求方对接结束后表单填写 | 结果确定时写入一次 |
| supply_satisfaction（供给方满意度） | SMALLINT | 整数 | 条件必填（result 已确定时必填） | L3 | 仅双方及授权角色可见；对外不返回 | 取值范围 1–5 | 必须为 1、2、3、4、5 之一；与 result 同步写入 | 供给方对接结束后表单填写 | 结果确定时写入一次 |

## 成交金额披露规则（验收标准 2）

- 成交金额 `deal_amount_cents` **默认 NULL**（空白），不填、不做披露（包含列表接口、详情接口、导出、打印、监控大盘在内一律视为空）。
- 只有在**双方**各自提交披露同意（系统收齐两份签名/电子确认，即 `disclosure_consent=true`）之后，成交金额才对双方企业及授权角色可见。**任何单方提交都不构成披露条件**（双端双确认是披露的唯一充分条件）；这与第 5 阶段 deal_recorded 的写入门 `both_confirmed=true` 是**独立**的两道闸。
- 单方提交或尝试写入金额且 `both_confirmed=false` 时，写入被拒绝并落审计事件 `amount_rejected_unconfirmed`（详见《阶段定义表》deal_recorded 行）。

## 与「招商商机」的区别（验收标准 3）

- 本对象（`kind=matched`）：会员对企业之间因供需意向形成的对接过程，目标是建立会员间连接；金额为可选、单位为分、默认空、仅在双方确认后记录；结果枚举 `deal / no_deal / on_hold`。
- 招商商机（`kind=attraction`，由 S1-DD-006 定义）：平台对**潜在客户企业**的招商过程，目标是签订平台租赁合同；全程 7 阶段（含 `lost`），且首年合同估值 `est_first_year_contract_value_cents` 为必填、以阶段 SLA 推进。
- 编码空间划分：`kind` 字段作为**鉴别列**（discriminator），在写入路径上由系统按业务上下文自动置值，避免同一编码被两类商机误用；详见《匹配类别枚举表》与 `match_vs_attraction_comparison.md`。

## 虚构示例（验收标准 3，非真实数据）

- 撮合商机（全流程）：`org_id=虚构组织A`，`kind=matched`，`demand_org_id=虚构企业A001（会员·需求方）`，`supply_org_id=虚构企业B002（会员·供给方）`，`source=ai_match（AI 匹配）`，`entry_id=虚构供需条目E-0001`，`match_record_id=虚构匹配记录M-0001`，`stage=deal_recorded`，`publisher_contact_id=虚构发布联系人D007（虚构企业A001 员工）`，`owner_contact_id=虚构员工C001`，`stage_entered_at_demand_published=2026-11-01 09:00 UTC`，`stage_entered_at_ai_matched=2026-11-01 09:05 UTC`，`stage_entered_at_staff_followup=2026-11-02 11:00 UTC`，`stage_entered_at_offline_meeting=2026-11-05 14:00 UTC`，`stage_entered_at_deal_recorded=2026-11-08 16:00 UTC`，`result=deal`，`no_deal_reason=NULL`，`deal_amount_cents=100000`（即 1,000.00 元，双方均已确认），`both_confirmed=true`，`disclosure_consent=true`，`demand_satisfaction=5`，`supply_satisfaction=4`。
- 撮合商机（未成交）：`org_id=虚构组织A`，`kind=matched`，`demand_org_id=虚构企业A001`，`supply_org_id=虚构企业C003`，`source=member_initiated（会员发起）`，`entry_id=虚构供需条目E-0002`，`match_record_id=NULL`，`stage=staff_followup`，`publisher_contact_id=虚构发布联系人D007`，`owner_contact_id=虚构员工C001`，`result=no_deal`，`no_deal_reason=供给方产能满档，无法承接`，`deal_amount_cents=NULL`，`both_confirmed=false`，`disclosure_consent=false`，`demand_satisfaction=3`，`supply_satisfaction=3`。
- 撮合商机（AI 匹配，阶段中）：`org_id=虚构组织A`，`kind=matched`，`demand_org_id=虚构企业D004`，`supply_org_id=虚构企业E005`，`source=ai_match`，`entry_id=虚构供需条目E-0003`，`match_record_id=虚构匹配记录M-0002`，`stage=staff_followup`，`publisher_contact_id=虚构发布联系人D008（虚构企业D004 员工）`，`owner_contact_id=虚构员工C001`，`result=NULL`（未定），`deal_amount_cents=NULL`，`both_confirmed=false`，`disclosure_consent=false`。
- 本字典全部示例均为虚构，不含任何真实个人信息或企业信息，不出现客户名称。
