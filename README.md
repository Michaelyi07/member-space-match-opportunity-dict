# 撮合商机字段字典与 5 阶段定义表（S1-DD-016）

本仓库交付 S1-DD-016 工单的全部文档与配套产物：

| 交付物 | 文件 | 说明 |
|---|---|---|
| **字段字典** | `match_opportunity_field_dictionary.md` / `.xlsx` | 含订单点名 15 字段 + 平台统一八列。每行：字段名 \| 类型 \| 长度/格式 \| 必填 \| 敏感级 \| 脱敏规则 \| 枚举/字典 \| 校验规则 \| 数据来源 \| 更新频率 |
| **阶段定义表** | `match_opportunity_stage_dictionary.md` / `.xlsx` | 5 阶段（需求发布 → AI 匹配 → 员工跟进 → 线下对接 → 成交记录），每行显式 `entry_condition` 与 `required_fields` |
| **类别枚举** | `match_kind_enum.md` / `.xlsx` | `matched` / `attraction` 两编码相互隔离，避免两类商机混用 |
| **对比表** | `match_vs_attraction_comparison.md` | 13 维度逐条区分撮合 vs 招商（参与方、阶段、金额约束、披露、终局、SLA 等） |
| **生成脚本** | `generate_xlsx.py` | 从 .md 源重新生成 4 个 .xlsx；修改 .md 后跑一遍即可保持双格式同步 |
| **校验脚本** | `validate_dict.py` | 对照 3 条 AC 机械化断言；详见下文「验证」 |
| **验证记录** | `verification_log.md` | 真实命令 + 原始输出 + 环境版本 |
| **交付简报** | `delivery_brief.md` | 承诺 → 交付逐条映射（内部审计） |

## 对接点（Stub 合同）

订单说明「无依赖」，但本字典引用了若干**其他工单**已有或将有的对象。下游集成工单以本表为对接合同：

| 引用对象 | 引用字段 | 引用方字段 | 对接工单 | 状态 |
|---|---|---|---|---|
| 供需条目 | `entry_id` | `match_deal.entry_id` | S1-DD-014 供需条目对象 | 外部 stub；本字典不展开 |
| 匹配记录 | `match_record_id` | `match_deal.match_record_id` | S3-TRK 匹配引擎 / S3-DASH | 外部 stub；本字典不展开 |
| 企业员工/联系人 | `owner_contact_id`, `demand_org_id`, `supply_org_id` | 本字典对应字段 | S2-CRM 成员对象 | 外部 stub |
| 互动记录 | （被关联） | S1-DD-004 互动记录的 `linked_opportunity_id` | S1-DD-004 | 引用已存在的字典；会议纪要承载在互动记录对象 |
| 招商商机 | `kind=attraction` | S1-DD-006 字段字典 | S1-DD-006 | 本字典 `kind=matched` 与其隔离 |

## 验证（3 条 AC 的机械化断言）

环境：Python ≥ 3.11，依赖 `openpyxl`。

```bash
# 1) 解析全部源文件并断言
python validate_dict.py
# -> 23/23 通过，退出码 0；任一失败打印 FAIL 并退出码 1。
```

校验内容（详见 `validate_dict.py` 源码注释）：
- **AC1**：阶段定义表恰有 5 行、`stage code` 与订单原文逐字一致（demand_published / ai_matched / staff_followup / offline_meeting / deal_recorded）、每行 `entry_condition` 与 `required_fields` 非空；跳步 `demand_published → offline_meeting` 不在合法迁移集合。
- **AC2**：字段字典含 `deal_amount_cents` / `both_confirmed` / `disclosure_consent` 三行；金额敏感级 = L4；校验规则显式写明「默认 NULL + 仅 `both_confirmed=true` 时可写」；阶段表 `deal_recorded` 行显式 `both_confirmed=true` 前提与 fail-closed 语义；模拟插入违反行被识别。
- **AC3**：字段字典含「与招商商机的本质区别」章节；`kind=matched / attraction` 编码隔离；对比表明确 5 阶段 vs 7 阶段、会员对会员 vs 平台对潜客、金额默认 NULL vs 首年合同估值必填。

## 快速查阅

成交金额的完整规则（与订单原文字面对齐）：
1. **默认空白**：未确认前 `deal_amount_cents DEFAULT NULL`，所有接口、导出、打印都把它视为空。
2. **写入需双方确认**：只有 `both_confirmed=true` 时才允许写入；违反规则的写入被拒绝并落审计事件 `amount_rejected_unconfirmed`。
3. **披露另需双方书面同意**：披露闸 `disclosure_consent=true` 与写入闸是独立的两道闸，双方**书面**同意后由系统置值。

5 阶段迁移规则：顺序固定（需求发布 → AI 匹配 → 员工跟进 → 线下对接 → 成交记录）；任何跳步写入返回 `422 UNPROCESSABLE ENTITY` 并落审计 `stage_jump_rejected`；不存在状态退化。

## 虚构数据声明

字典与示例全部为**虚构数据**，不含任何真实个人或企业信息，不出现客户名称。`README.md` 与字典中出现的 UUID、企业名、员工名仅用于说明字段语义。

## 版本

- v1.0 · 2026-12-02 · 初稿，对应订单第一阶段 S1 蓝图与命名 · 数据字典与标签字典初稿。
