# 撮合商机 5 阶段定义表 · 初稿

- 工单：S1-DD-016 会员空间平台 · 撮合商机对象字段字典
- 范围：定义撮合商机（`kind=matched`）从发起到关单的 5 个阶段，每阶段的**进入条件**与**必填字段**。
- 版本：v1.0（2026-12-02）
- 配套文件：`match_opportunity_stage_dictionary.xlsx`（本表 xlsx 版）、`match_opportunity_field_dictionary.md` / `.xlsx`（字段字典）

## 5 个阶段总览

订单原文阶段名（逐字）：需求发布 → AI 匹配 → 员工跟进 → 线下对接 → 成交记录。系统内 machine name：

| 顺序 | 阶段名（中文） | stage code | 含义 |
|---|---|---|---|
| 1 | 需求发布 | `demand_published` | 会员发布供需条目并通过审核 |
| 2 | AI 匹配 | `ai_matched` | 平台 AI 模型给出匹配候选项 |
| 3 | 员工跟进 | `staff_followup` | 员工认领该商机并启动人工跟进 |
| 4 | 线下对接 | `offline_meeting` | 双方确认线下对接时间地点并实际会面 |
| 5 | 成交记录 | `deal_recorded` | 对接结果写入，成交金额（可选、双方确认）落库 |

## 阶段定义（验收标准 1：进入条件 + 必填字段）

| stage code | 阶段名 | entry_condition（进入条件） | required_fields（本阶段必填字段） | 备注 |
|---|---|---|---|---|
| demand_published | 需求发布 | 会员在小程序或工作台提交供需条目，且审核状态为 `published`（见 S1-DD-014 供需条目字典的 `status` 字段） | `entry_id`、`demand_org_id`、`publisher_contact_id`（需求方企业发布对接的发起人，非平台员工 followup 负责人）、`stage_entered_at_demand_published` | 商机主键在本阶段创建；`stage_entered_at_*` 由系统按事件时间写入 |
| ai_matched | AI 匹配 | AI 匹配引擎返回 `match_score >= threshold`（阈值由 S3-TRK 匹配调优工单定义，见对接点）；本阶段仅当 `source=ai_match` 时进入 | `match_record_id`（引用匹配记录对象）、`supply_org_id`（由匹配记录带出）、`stage_entered_at_ai_matched` | 若 `source=member_initiated / referral / event`，本阶段可直接跳过到 staff_followup，但 `match_record_id` 仅在 ai_match 来源必填 |
| staff_followup | 员工跟进 | 员工或 `member_manager` 角色在工作台认领；从 demand_published 或 ai_matched 进入均须经过本阶段才允许进入下一阶段（**不可跳步**） | `owner_contact_id`（平台接单员工，商机负责人）、`stage_entered_at_staff_followup` | 认领即写入；任何员工变更仅刷新 owner_contact_id 不重置 stage_entered_at；与 publisher_contact_id 分别记录、职责不同 |
| offline_meeting | 线下对接 | 双方确认会面时间与地点（会议纪要由 S1-DD-004 互动记录承载） | `stage_entered_at_offline_meeting` | 本阶段不要求新字段，仅记录阶段时间；会议纪要记在互动记录对象 |
| deal_recorded | 成交记录 | 双方确认对接结果（`result in (deal, no_deal, on_hold)`）且需要写入金额时满足 `both_confirmed=true` | `result`、`stage_entered_at_deal_recorded`；`result=deal` 时追加 `deal_amount_cents`（**前提：`both_confirmed=true`**）、`demand_satisfaction`、`supply_satisfaction`；`result=no_deal` 时追加 `no_deal_reason`；`result=on_hold` 时仅追加 `no_deal_reason` 为空字符串或留空均可，金额必须 NULL | 金额 fail-closed：`deal_amount_cents IS NOT NULL AND both_confirmed=false` 的行永不存在；披露须另满足 `disclosure_consent=true` |

## 阶段迁移规则

- 顺序固定：`demand_published` → `ai_matched`（条件可选）→ `staff_followup` → `offline_meeting` → `deal_recorded`。
- 任何**跳步写入**被拒绝：例如从 `demand_published` 直接到 `offline_meeting`（未经过 `staff_followup`），写入会返回 `422 UNPROCESSABLE ENTITY`，落审计事件 `stage_jump_rejected`；不存在状态退化（deleted_at 置空前可终止流程并写入 `result`）。
- 单次写入引发的迁移至多一步；批量迁移必须逐行串行执行以避免 owner 信息不一致。

## 虚构迁移示例

- 合法：`demand_published(2026-11-01 09:00) → ai_matched(09:05) → staff_followup(11-02 11:00) → offline_meeting(11-05 14:00) → deal_recorded(11-08 16:00)`
- 合法跳过：`source=referral` 时 `demand_published → staff_followup → offline_meeting → deal_recorded`
- 非法：`demand_published → offline_meeting`（跳 staff_followup），拒绝并返回 422
- 非法：`offline_meeting → ai_matched`（状态退化），拒绝

## AC 对应

| AC | 在本表/配套表中的证据 |
|---|---|
| AC1（5 阶段 + 进入条件 + 必填字段） | 上表 5 行；`validate_dict.py` 断言 `COUNT(DISTINCT stage)=5`、`entry_condition` 与 `required_fields` 每行非空 |
| AC2（金额默认空 / 双方确认才记录 / 披露双方决定） | `deal_recorded` 行 required_fields 中 `deal_amount_cents` 显式带前提 `both_confirmed=true`；字段字典 L4 行披露规则独立章节；fail-closed 校验由 `validate_dict.py` 模拟验证 |
| AC3（与招商商机区别） | 见 `match_vs_attraction_comparison.md`：阶段数、参与方、金额约束、kind 编码四列对比 |
