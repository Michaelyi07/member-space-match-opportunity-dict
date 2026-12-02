# Verification log — S1-DD-016

## Environment

* OS: Windows 10/11 64-bit
* Python 3.13.12（shared runtime）
* openpyxl 3.1.5（xlsx 生成与解析）
* 无数据库依赖 — 纯文档验证

## 1. 生成 xlsx 自 .md 源

```cmd
cd <repo>
python generate_xlsx.py
```

输出（实测）：

```
wrote match_opportunity_field_dictionary.xlsx: 2 sheets, 8 common + 20 business rows
wrote match_opportunity_stage_dictionary.xlsx: 5 stage rows
wrote match_kind_enum.xlsx: 2 codes
wrote match_vs_attraction_comparison.xlsx: 14 dimensions
```

## 2. 运行校验脚本（逐条 AC 断言 + 跨表一致性）

```cmd
python validate_dict.py
```

输出（实测，23/23 PASS，退出码 0）：

```
PASS | G0 文件齐全可解析 | field=3 stage=3 kind=1 cmp=1
PASS | AC1-a 阶段定义表存在 2 张表格（总览+定义） | stage_md has 3 tables
PASS | AC1-b 阶段表行数=5 | rows=5
PASS | AC1-c 5 个 stage code 与订单原文逐字一致 | stages=['demand_published', 'ai_matched', 'staff_followup', 'offline_meeting', 'deal_recorded']
PASS | AC1-d 每行 entry_condition 非空 | empty=[]
PASS | AC1-e 每行 required_fields 非空 | empty=[]
PASS | AC1-f stage xlsx 行数=5 | xlsx rows=5
PASS | AC2-a 字段字典含 deal_amount_cents / both_confirmed / disclosure_consent 三行 | deal=True both=True disc=True
PASS | AC2-b deal_amount_cents 敏感级=L4 | L4 in sensitivity col: **L4**
PASS | AC2-c deal_amount_cents 校验规则含 默认NULL + both_confirmed=true 前提 | check-rule col mentions both
PASS | AC2-d 阶段表 deal_recorded 行写明 both_confirmed=true 前提 + fail-closed | deal_recorded row text
PASS | AC2-e match_kind 提供 matched/attraction 两枚举相互隔离 | codes=['matched', 'attraction']
PASS | AC3-a 字段字典含『与招商商机的本质区别』章节 | section heading
PASS | AC3-b 字段字典含 kind=matched / attraction 编码隔离说明 | kind discriminator
PASS | AC3-c 对比表明确 5 阶段 vs 7 阶段 | stage counts present
PASS | AC3-d 对比表明确会员对会员 vs 平台对潜客 | actor wording
PASS | AC3-e 对比表明确金额可选(默认NULL) vs 必填(首年合同估值) | amount wording
PASS | AC3-f 对比表含 kind 编码隔离行 | kind row
PASS | AC2-f fail-closed 校验逻辑（模拟）：违反行必须触发拒绝 | deal_amount_cents NOT NULL + both_confirmed=false => must be rejected by CHECK
PASS | AC1-g 跳步 demand_published → offline_meeting 不在合法迁移集合 | illegal jump must be rejected (modeled check)
PASS | X1 字段字典同时含 publisher_contact_id 与 owner_contact_id（分字段） | publisher=True owner=True
PASS | X2 demand_published 阶段必填 publisher_contact_id（非 owner） | demand_published required_fields=`entry_id`、`demand_org_id`、`publisher_contact_id`（需求方企业发布对接的发起人，非平台员工 followup 负责人）、`stage_entered_at_demand_published`
PASS | X3 staff_followup 阶段必填 owner_contact_id（非 publisher） | staff_followup required_fields=`owner_contact_id`（平台接单员工，商机负责人）、`stage_entered_at_staff_followup`
---
SUMMARY: 23/23 checks passed
```

## 3. AC ↔ 证据映射

| AC（验收标准原文） | 证据文件 | 关键行/断言 |
|---|---|---|
| 1. Clearly specify the entry conditions and required fields for each of the 5 stages | `match_opportunity_stage_dictionary.md` 的 5 行表 + `.xlsx` 复刻 | `validate_dict.py` 的 AC1-a 到 AC1-g 全过 |
| 2. Clearly state that the deal amount is left blank by default and is only recorded upon mutual agreement | `match_opportunity_field_dictionary.md` 的 `deal_amount_cents` 行 + 「成交金额披露规则」节 + 阶段表 `deal_recorded` 行 | `validate_dict.py` 的 AC2-a 到 AC2-f 全过 |
| 3. Clearly state the difference from investment attraction opportunities | 字段字典§「与『招商商机』的本质区别」 + `match_vs_attraction_comparison.md` + `match_kind_enum.md` | `validate_dict.py` 的 AC3-a 到 AC3-f 全过 |

## 4. 失败即拒入的证据路径

- `deal_amount_cents IS NOT NULL AND both_confirmed=false` 的行永不存在：字段字典、阶段表、AC2-f 模拟三处一致。
- 跳步失败：`demand_published → offline_meeting` 在代码模型中不在合法迁移集合（AC1-g），系统实现时应返回 422。
- `kind` discriminator：两个值 `matched`/`attraction` 唯一不重叠（AC2-e），任何 write 路径置错值会在集成测试被自动发现（README §对接点）。
- **跨文件语义一致**（独立审查反馈新增）：`publisher_contact_id`（需求方企业发布对接发起人）与 `owner_contact_id`（平台接单员工·商机负责人）分别命名，分字段落字典与阶段表；validate_dict.py 的 X1/X2/X3 断言跨表一致性，杜绝 dictionary 与阶段表对同一字段的语义漂移。
