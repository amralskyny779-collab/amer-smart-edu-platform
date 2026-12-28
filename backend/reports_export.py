"""Multi-format RTL Arabic gradebook & report exporter (.xlsx, .csv, printable HTML/PDF) — Light Ivory, Gold & Emerald theme."""
from __future__ import annotations

import csv
import html
import io
from datetime import datetime
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from backend.config import PLATFORM_NAME, PLATFORM_OWNER, PLATFORM_SLOGAN

BANNER_BG = "F7EFE0"
HEADER_BG = "F3EAD6"
GOLD = "C9921A"
GOLD_LIGHT = "FDF4DC"
INK = "1F1C18"
ZEBRA = "FAF7F2"
BORDER_COLOR = "DECFA8"
WHITE = "FFFFFF"


def _thin_border() -> Border:
    side = Side(border_style="thin", color=BORDER_COLOR)
    return Border(left=side, right=side, top=side, bottom=side)


def build_excel_report(
    title: str,
    subtitle: str,
    headers: list[str],
    rows: list[list[Any]],
    summary_pairs: list[tuple[str, Any]] | None = None,
) -> bytes:
    """Build a polished RTL Arabic Excel (.xlsx) workbook in Warm Ivory & Gold."""
    wb = Workbook()
    ws = wb.active
    ws.title = "التقرير الرسمي"
    ws.sheet_view.rightToLeft = True

    col_count = max(len(headers), 4)
    last_col = get_column_letter(col_count)

    ws.merge_cells(f"A1:{last_col}1")
    c1 = ws["A1"]
    c1.value = f"{PLATFORM_NAME} — {PLATFORM_SLOGAN}"
    c1.font = Font(name="Calibri", size=16, bold=True, color=INK)
    c1.fill = PatternFill("solid", fgColor=BANNER_BG)
    c1.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 34

    ws.merge_cells(f"A2:{last_col}2")
    c2 = ws["A2"]
    c2.value = f"{title}  |  {subtitle}  |  تاريخ الإصدار: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    c2.font = Font(name="Calibri", size=11, bold=True, color="5A4517")
    c2.fill = PatternFill("solid", fgColor=HEADER_BG)
    c2.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 24

    current_row = 4
    border = _thin_border()
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=current_row, column=col_idx, value=h)
        cell.font = Font(name="Calibri", size=11, bold=True, color=INK)
        cell.fill = PatternFill("solid", fgColor=GOLD)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[current_row].height = 28
    header_row_idx = current_row
    current_row += 1

    for r_idx, row_vals in enumerate(rows):
        fill = PatternFill("solid", fgColor=ZEBRA if r_idx % 2 == 1 else WHITE)
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=current_row, column=c_idx, value="" if val is None else val)
            cell.font = Font(name="Calibri", size=10.5, color=INK)
            cell.fill = fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[current_row].height = 22
        current_row += 1

    if summary_pairs:
        current_row += 1
        ws.merge_cells(f"A{current_row}:{last_col}{current_row}")
        sc = ws.cell(row=current_row, column=1, value="ملخص الإحصائيات والنتائج")
        sc.font = Font(name="Calibri", size=11, bold=True, color=INK)
        sc.fill = PatternFill("solid", fgColor=HEADER_BG)
        sc.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[current_row].height = 24
        current_row += 1
        for k, v in summary_pairs:
            ck = ws.cell(row=current_row, column=1, value=k)
            ck.font = Font(name="Calibri", size=10.5, bold=True, color=INK)
            ck.fill = PatternFill("solid", fgColor=GOLD_LIGHT)
            ck.border = border
            ck.alignment = Alignment(horizontal="right", vertical="center")
            ws.merge_cells(f"B{current_row}:{last_col}{current_row}")
            cv = ws.cell(row=current_row, column=2, value=v)
            cv.font = Font(name="Calibri", size=10.5, bold=True, color=INK)
            cv.border = border
            cv.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[current_row].height = 21
            current_row += 1

    current_row += 1
    ws.merge_cells(f"A{current_row}:{last_col}{current_row}")
    fc = ws.cell(row=current_row, column=1, value=f"وثيقة صادرة آلياً عن {PLATFORM_NAME} — المدير العام: {PLATFORM_OWNER}")
    fc.font = Font(name="Calibri", size=9.5, italic=True, color="6A6053")
    fc.alignment = Alignment(horizontal="center", vertical="center")

    for col_idx in range(1, col_count + 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(str(headers[col_idx - 1])) if col_idx - 1 < len(headers) else 10
        for row_vals in rows[:200]:
            if col_idx - 1 < len(row_vals) and row_vals[col_idx - 1] is not None:
                max_len = max(max_len, len(str(row_vals[col_idx - 1])))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 38)

    ws.freeze_panes = f"A{header_row_idx + 1}"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_csv_report(headers: list[str], rows: list[list[Any]]) -> bytes:
    """Build UTF-8 with BOM CSV so Arabic opens seamlessly in Excel."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    return ("\ufeff" + out.getvalue()).encode("utf-8")


def build_printable_html_report(
    title: str,
    subtitle: str,
    headers: list[str],
    rows: list[list[Any]],
    summary_pairs: list[tuple[str, Any]] | None = None,
) -> str:
    """Build an official RTL printable HTML/PDF grade transcript styled in Light Ivory & Gold."""
    esc = html.escape
    th_html = "".join(f"<th>{esc(str(h))}</th>" for h in headers)
    tr_html = "".join(
        "<tr>" + "".join(f"<td>{esc('—' if v is None or v == '' else str(v))}</td>" for v in row) + "</tr>"
        for row in rows
    ) or f'<tr><td colspan="{len(headers)}" style="padding:20px;color:#786f63;">لا توجد بيانات متاحة حالياً ضمن هذا التقرير</td></tr>'

    summary_html = ""
    if summary_pairs:
        items = "".join(
            f'<div class="sum-card"><div class="sum-k">{esc(str(k))}</div><div class="sum-v">{esc(str(v))}</div></div>'
            for k, v in summary_pairs
        )
        summary_html = f'<div class="summary-grid">{items}</div>'

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(title)} — {esc(PLATFORM_NAME)}</title>
<style>
  @page {{ size: A4 landscape; margin: 12mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Cairo', 'Noto Sans Arabic', 'DejaVu Sans', Tahoma, sans-serif;
    background: #faf7f2;
    color: #1f1c18;
    margin: 0;
    padding: 20px;
    direction: rtl;
  }}
  .sheet {{
    max-width: 1180px;
    margin: 0 auto;
    background: #ffffff;
    border: 2px solid #c9921a;
    border-radius: 12px;
    overflow: hidden;
  }}
  .banner {{
    background: #f7efe0;
    color: #1f1c18;
    padding: 20px 26px;
    border-bottom: 4px solid #c9921a;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    flex-wrap: wrap;
  }}
  .banner h1 {{ margin: 0 0 4px; font-size: 22px; color: #8c6007; }}
  .banner .slogan {{ font-size: 13px; color: #15803d; font-weight: 800; }}
  .meta-box {{ text-align: left; font-size: 12.5px; color: #4a433a; line-height: 1.7; }}
  .content {{ padding: 20px 24px 26px; }}
  .report-head {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 10px; }}
  .report-head h2 {{ margin: 0; font-size: 19px; color: #1f1c18; }}
  .report-head .sub {{ font-size: 13px; color: #6a6053; margin-top: 2px; }}
  .print-btn {{ background: #c9921a; color: #1f190d; border: none; padding: 9px 18px; border-radius: 8px; font-weight: 800; cursor: pointer; font-family: inherit; font-size: 13.5px; }}
  .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; margin-bottom: 16px; }}
  .sum-card {{ background: #fdf4dc; border: 1px solid #dfc484; border-radius: 8px; padding: 10px 14px; text-align: center; }}
  .sum-k {{ font-size: 12px; color: #785509; font-weight: 700; }}
  .sum-v {{ font-size: 19px; color: #1f1c18; font-weight: 900; margin-top: 2px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th {{ background: #f3ead6; color: #1f1c18; padding: 10px 8px; border: 1px solid #decfa8; font-weight: 800; text-align: center; }}
  td {{ padding: 8px; border: 1px solid #e4dac6; text-align: center; vertical-align: middle; }}
  tbody tr:nth-child(even) {{ background: #faf7f2; }}
  .footer {{ margin-top: 22px; padding-top: 14px; border-top: 1px dashed #decfa8; display: flex; justify-content: space-between; font-size: 12.5px; color: #4a433a; font-weight: 700; }}
  @media print {{ body {{ background: #fff; padding: 0; }} .sheet {{ border: 1px solid #c9921a; border-radius: 0; max-width: none; }} .print-btn {{ display: none; }} }}
</style>
</head>
<body>
<div class="sheet">
  <div class="banner">
    <div>
      <h1>{esc(PLATFORM_NAME)}</h1>
      <div class="slogan">{esc(PLATFORM_SLOGAN)} • جمهورية العراق — المناهج الرسمية المعتمدة</div>
    </div>
    <div class="meta-box">
      <div>تاريخ الإصدار: {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
      <div>المدير العام: {esc(PLATFORM_OWNER)}</div>
    </div>
  </div>
  <div class="content">
    <div class="report-head">
      <div><h2>{esc(title)}</h2><div class="sub">{esc(subtitle)}</div></div>
      <button class="print-btn" onclick="window.print()">طباعة / حفظ كملف PDF</button>
    </div>
    {summary_html}
    <table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>
    <div class="footer">
      <span>اعتماد الإدارة العامة: {esc(PLATFORM_OWNER)}</span>
      <span>وثيقة رسمية إلكترونية صادرة من {esc(PLATFORM_NAME)}</span>
    </div>
  </div>
</div>
</body>
</html>"""


def build_simple_pdf_bytes(title: str, subtitle: str, headers: list[str], rows: list[list[Any]]) -> bytes:
    try:
        import pymupdf

        html_str = build_printable_html_report(title, subtitle, headers, rows)
        story = pymupdf.Story(html=html_str)
        buf = io.BytesIO()
        writer = pymupdf.DocumentWriter(buf)
        mediabox = pymupdf.paper_rect("a4-l")
        where = mediabox + (18, 18, -18, -18)
        more = 1
        while more:
            dev = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev)
            writer.end_page()
        writer.close()
        return buf.getvalue()
    except Exception:
        return build_printable_html_report(title, subtitle, headers, rows).encode("utf-8")
