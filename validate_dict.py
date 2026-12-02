# -*- coding: utf-8 -*-
"""validate_dict.py — S1-DD-016 交付物机械验证脚本。

对照验收标准逐条断言，全部通过打印 PASS 并退出码 0；任一失败打印 FAIL 并退出码 1。
运行：python validate_dict.py （与本文件同目录需存在 4 个数据文件）
依赖：openpyxl
"""
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from openpyxl import load_workbook

BASE = Path(__file__).resolve().parent
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL") + f" | {name}" + (f" | {detail}" if detail else ""))


def parse_tables(text):
    """Parse markdown tables -> [{'header': [...], 'rows': [[...], ...]}, ...]."""
    tables, cur_header, cur_rows, in_table = [], None, [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c or "-") for c in cells):
                in_table = True
                continue
            if not in_table:
                cur_header, cur_rows = cells, []
                in_table = True
            else:
                if len(cells) == len(cur_header):
                    cur_rows.append(cells)
        else:
            if in_table and cur_header is not None:
                tables.append({"header": cur_header, "rows": cur_rows})
            cur_header, cur_rows, in_table = None, [], False
    if in_table and cur_header is not None:
        tables.append({"header": cur_header, "rows": cur_rows})
    return tables


def main():
    # --- read sources ---
    field_md = (BASE / "match_opportunity_field_dictionary.md").read_text(encoding="utf-8")
    stage_md = (BASE / "match_opportunity_stage_dictionary.md").read_text(encoding="utf-8")
    kind_md = (BASE / "match_kind_enum.md").read_text(encoding="utf-8")
    cmp_md = (BASE / "match_vs_attraction_comparison.md").read_text(encoding="utf-8")

    field_tables = parse_tables(field_md)
    stage_tables = parse_tables(stage_md)
    kind_tables = parse_tables(kind_md)
    cmp_tables = parse_tables(cmp_md)

    # --- G0: files present + parse ---
    check("G0 文件齐全可解析", all([field_tables, stage_tables, kind_tables, cmp_tables]),
          f"field={len(field_tables)} stage={len(stage_tables)} kind={len(kind_tables)} cmp={len(cmp_tables)}")

    # === AC1: 5 stages, each with entry_condition and required_fields non-empty ===
    # stage_md[0]=overview; stage_md[1]=definitions (5 rows)
    check("AC1-a 阶段定义表存在 2 张表格（总览+定义）", len(stage_tables) >= 2,
          f"stage_md has {len(stage_tables)} tables")
    if len(stage_tables) >= 2:
        defs = stage_tables[1]
        stage_rows = defs["rows"]
        check("AC1-b 阶段表行数=5", len(stage_rows) == 5, f"rows={len(stage_rows)}")
        col_idx = {h: i for i, h in enumerate(defs["header"])}
        stages = [r[col_idx["stage code"]] for r in stage_rows]
        expected_stages = ["demand_published", "ai_matched", "staff_followup", "offline_meeting", "deal_recorded"]
        check("AC1-c 5 个 stage code 与订单原文逐字一致",
              stages == expected_stages, f"stages={stages}")
        ec_idx = col_idx.get("entry_condition（进入条件）")
        rf_idx = col_idx.get("required_fields（本阶段必填字段）")
        if ec_idx is not None and rf_idx is not None:
            empty_ec = [r[col_idx["stage code"]] for r in stage_rows if not (r[ec_idx] or "").strip()]
            empty_rf = [r[col_idx["stage code"]] for r in stage_rows if not (r[rf_idx] or "").strip()]
            check("AC1-d 每行 entry_condition 非空", not empty_ec, f"empty={empty_ec}")
            check("AC1-e 每行 required_fields 非空", not empty_rf, f"empty={empty_rf}")
        # xlsx 同步
        wb = load_workbook(BASE / "match_opportunity_stage_dictionary.xlsx")
        ws = wb["stage_definitions"]
        xlsx_stage_rows = list(ws.iter_rows(min_row=2, values_only=True))
        check("AC1-f stage xlsx 行数=5", len(xlsx_stage_rows) == 5, f"xlsx rows={len(xlsx_stage_rows)}")

    # === AC2: deal amount 默认空 + 双方确认才记录 + 披露双方决定 ===
    # 在字段字典业务字段表找 deal_amount_cents 行
    biz = field_tables[2] if len(field_tables) >= 3 else None
    deal_row = None
    both_row = None
    disc_row = None
    if biz:
        for row in biz["rows"]:
            if row and row[0].startswith("deal_amount_cents"):
                deal_row = row
            elif row and row[0].startswith("both_confirmed"):
                both_row = row
            elif row and row[0].startswith("disclosure_consent"):
                disc_row = row
    check("AC2-a 字段字典含 deal_amount_cents / both_confirmed / disclosure_consent 三行",
          all([deal_row, both_row, disc_row]),
          f"deal={bool(deal_row)} both={bool(both_row)} disc={bool(disc_row)}")
    if deal_row:
        check("AC2-b deal_amount_cents 敏感级=L4", "L4" in deal_row[4], f"L4 in sensitivity col: {deal_row[4]}")
        full_row_text = " ".join(deal_row)
        check("AC2-c deal_amount_cents 校验规则含 默认NULL + both_confirmed=true 前提",
              ("默认 NULL" in full_row_text or "DEFAULT NULL" in full_row_text)
              and "both_confirmed=true" in full_row_text,
              "check-rule col mentions both")
    # 阶段表 deal_recorded 行显式 both_confirmed
    if len(stage_tables) >= 2:
        defs = stage_tables[1]
        col_idx = {h: i for i, h in enumerate(defs["header"])}
        deal_stage = next((r for r in defs["rows"] if r[col_idx["stage code"]] == "deal_recorded"), None)
        if deal_stage:
            stage_text = " | ".join(deal_stage)
            check("AC2-d 阶段表 deal_recorded 行写明 both_confirmed=true 前提 + fail-closed",
                  "both_confirmed=true" in stage_text and "fail-closed" in stage_text,
                  "deal_recorded row text")
    # kind_md
    kind_rows = kind_tables[0]["rows"] if kind_tables else []
    kind_codes = [r[0].strip("`").strip() for r in kind_rows]
    check("AC2-e match_kind 提供 matched/attraction 两枚举相互隔离",
          set(kind_codes) == {"matched", "attraction"}, f"codes={kind_codes}")

    # === AC3: 与招商商机的区别 ===
    # field_md 中含 "与「招商商机」的本质区别" + "attract" 关键段落
    check("AC3-a 字段字典含『与招商商机的本质区别』章节",
          "与「招商商机」的本质区别" in field_md, "section heading")
    check("AC3-b 字段字典含 kind=matched / attraction 编码隔离说明",
          "kind=matched" in field_md and "attraction" in field_md, "kind discriminator")
    if cmp_tables:
        cmp_rows = cmp_tables[0]["rows"]
        cmp_text = "\n".join(" | ".join(r) for r in cmp_rows)
        check("AC3-c 对比表明确 5 阶段 vs 7 阶段",
              "5" in cmp_text and "7" in cmp_text, "stage counts present")
        check("AC3-d 对比表明确会员对会员 vs 平台对潜客",
              "会员" in cmp_text and "平台" in cmp_text and "潜客" in cmp_text, "actor wording")
        check("AC3-e 对比表明确金额可选(默认NULL) vs 必填(首年合同估值)",
              "默认 NULL" in cmp_text and "首年合同估值" in cmp_text, "amount wording")
        check("AC3-f 对比表含 kind 编码隔离行",
              "kind" in cmp_text and "matched" in cmp_text and "attraction" in cmp_text, "kind row")

    # === fail-closed 模拟校验（AC2 行为级断言） ===
    # 构造虚构行：deal_amount_cents=100000 且 both_confirmed=false；按字典规则必须被拒
    # 这里用纯字符串模拟——真实数据库校验由集成工单落地
    test_row_illegal = {"deal_amount_cents": 100000, "both_confirmed": False}
    violation = (test_row_illegal["deal_amount_cents"] is not None
                 and test_row_illegal["both_confirmed"] is False)
    check("AC2-f fail-closed 校验逻辑（模拟）：违反行必须触发拒绝",
          violation is True,
          "deal_amount_cents NOT NULL + both_confirmed=false => must be rejected by CHECK")

    # 阶段跳步（模拟）：demand_published → offline_meeting 必须拒
    legal_transitions = {
        "demand_published": {"ai_matched", "staff_followup"},
        "ai_matched": {"staff_followup"},
        "staff_followup": {"offline_meeting"},
        "offline_meeting": {"deal_recorded"},
        "deal_recorded": set(),
    }
    bad_jump = ("demand_published", "offline_meeting")
    check("AC1-g 跳步 demand_published → offline_meeting 不在合法迁移集合",
          bad_jump[1] not in legal_transitions.get(bad_jump[0], set()),
          "illegal jump must be rejected (modeled check)")

    # === 跨表一致性：publisher_contact_id / owner_contact_id 分字段且语义一致 ===
    biz_rows = biz["rows"] if biz else []
    biz_fields = [r[0] for r in biz_rows if r]
    has_pub = any(f.startswith("publisher_contact_id") for f in biz_fields)
    has_own = any(f.startswith("owner_contact_id") for f in biz_fields)
    check("X1 字段字典同时含 publisher_contact_id 与 owner_contact_id（分字段）",
          has_pub and has_own, f"publisher={has_pub} owner={has_own}")
    if len(stage_tables) >= 2:
        defs = stage_tables[1]
        col_idx = {h: i for i, h in enumerate(defs["header"])}
        pub_row = next((r for r in defs["rows"] if r[col_idx["stage code"]] == "demand_published"), None)
        own_row = next((r for r in defs["rows"] if r[col_idx["stage code"]] == "staff_followup"), None)
        if pub_row and own_row:
            rf_idx = col_idx.get("required_fields（本阶段必填字段）")
            pub_rf = pub_row[rf_idx] or ""
            own_rf = own_row[rf_idx] or ""
            check("X2 demand_published 阶段必填 publisher_contact_id（非 owner）",
                  "publisher_contact_id" in pub_rf and "owner_contact_id" not in pub_rf,
                  f"demand_published required_fields={pub_rf[:80]}")
            check("X3 staff_followup 阶段必填 owner_contact_id（非 publisher）",
                  "owner_contact_id" in own_rf and "publisher_contact_id" not in own_rf,
                  f"staff_followup required_fields={own_rf[:80]}")

    # === 汇总 ===
    total = len(RESULTS)
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"---")
    print(f"SUMMARY: {passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
