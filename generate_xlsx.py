# -*- coding: utf-8 -*-
"""Regenerate the three xlsx files from the .md sources so the pair always agree.

Run: python generate_xlsx.py
Deps: openpyxl
"""
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from openpyxl import Workbook
from openpyxl.styles import Font

BASE = Path(__file__).resolve().parent
HEADER_FONT = Font(bold=True)


def iter_md_tables(md_path: Path):
    """Yield (header, [row, row, ...]) for each markdown table in the file."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and lines[i].rstrip().endswith("|"):
            header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            i += 1
            if i >= len(lines) or not re.match(r"^\s*\|[\s\-:|]+\|\s*$", lines[i]):
                continue
            i += 1
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|") and lines[i].rstrip().endswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(cells) == len(header):
                    rows.append(cells)
                i += 1
            yield header, rows
        else:
            i += 1


def write_sheet(ws, header, rows):
    ws.append(header)
    for c in ws[1]:
        c.font = HEADER_FONT
    for row in rows:
        ws.append(row)
    for idx, col in enumerate(ws.columns, 1):
        width = max((len(str(cell.value)) if cell.value else 0) for cell in col)
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = min(width + 2, 60)


def dump(md_name: str, sheet_names: list[str], xlsx_name: str):
    tables = list(iter_md_tables(BASE / md_name))
    if not tables:
        raise SystemExit(f"no markdown tables found in {md_name}")
    if len(tables) < len(sheet_names):
        raise SystemExit(f"{md_name}: expected >= {len(sheet_names)} tables, got {len(tables)}")

    wb = Workbook()
    wb.remove(wb.active)
    for sheet_name, (header, rows) in zip(sheet_names, tables):
        ws = wb.create_sheet(title=sheet_name)
        write_sheet(ws, header, rows)
    wb.save(BASE / xlsx_name)
    total_rows = sum(len(rows) for _, rows in tables[: len(sheet_names)])
    print(f"wrote {xlsx_name}: {len(sheet_names)} sheets, {total_rows} data rows from {md_name}")


def main() -> int:
    # match_opportunity_field_dictionary.md: skip the sensitive-level table (L1..L4 definitions),
    # keep the two dictionary tables (public + business fields).
    tables = list(iter_md_tables(BASE / "match_opportunity_field_dictionary.md"))
    if len(tables) < 3:
        raise SystemExit("field dictionary md missing expected tables")
    dict_tables = [tables[1], tables[2]]  # public + business
    wb = Workbook()
    wb.remove(wb.active)
    for sheet_name, (header, rows) in zip(["common_fields", "business_fields"], dict_tables):
        ws = wb.create_sheet(title=sheet_name)
        write_sheet(ws, header, rows)
    wb.save(BASE / "match_opportunity_field_dictionary.xlsx")
    print(
        f"wrote match_opportunity_field_dictionary.xlsx: 2 sheets, "
        f"{len(dict_tables[0][1])} common + {len(dict_tables[1][1])} business rows"
    )

    # stage dictionary
    stage_tables = list(iter_md_tables(BASE / "match_opportunity_stage_dictionary.md"))
    if len(stage_tables) < 2:
        raise SystemExit("stage dictionary md missing expected tables")
    definitions = stage_tables[1]  # the 5-row table, after the overview
    assert len(definitions[1]) == 5, f"AC1 requires 5 stage rows, got {len(definitions[1])}"
    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet(title="stage_definitions")
    write_sheet(ws, definitions[0], definitions[1])
    wb.save(BASE / "match_opportunity_stage_dictionary.xlsx")
    print(f"wrote match_opportunity_stage_dictionary.xlsx: 5 stage rows")

    # kind enum
    enum_tables = list(iter_md_tables(BASE / "match_kind_enum.md"))
    if len(enum_tables) < 1:
        raise SystemExit("kind enum md missing table")
    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet(title="match_kind")
    write_sheet(ws, enum_tables[0][0], enum_tables[0][1])
    wb.save(BASE / "match_kind_enum.xlsx")
    print(f"wrote match_kind_enum.xlsx: {len(enum_tables[0][1])} codes")

    # comparison table
    cmp_tables = list(iter_md_tables(BASE / "match_vs_attraction_comparison.md"))
    if len(cmp_tables) < 1:
        raise SystemExit("comparison md missing table")
    wb = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet(title="match_vs_attraction")
    write_sheet(ws, cmp_tables[0][0], cmp_tables[0][1])
    wb.save(BASE / "match_vs_attraction_comparison.xlsx")
    print(f"wrote match_vs_attraction_comparison.xlsx: {len(cmp_tables[0][1])} dimensions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
