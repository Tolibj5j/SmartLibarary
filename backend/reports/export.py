import io
from pathlib import Path

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
]


def _safe_cell(v):
    # Excel formula injection'dan himoya: = + - @ bilan boshlangan matn
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@"):
        return "'" + v
    return v


def fill_sheet(ws, columns, rows):
    ws.append(columns)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="17493F")
    for r in rows:
        ws.append([_safe_cell(v) for v in r])
    for i, col in enumerate(columns, 1):
        width = max([len(str(col))] + [len(str(r[i - 1])) for r in rows[:500] if i - 1 < len(r)])
        ws.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 8), 50)
    ws.freeze_panes = "A2"


def xlsx_response(sheets, filename):
    """sheets: [(nomi, ustunlar, qatorlar), ...]"""
    wb = Workbook()
    wb.remove(wb.active)
    for name, columns, rows in sheets:
        fill_sheet(wb.create_sheet(name[:31]), columns, rows)
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(), content_type=XLSX)
    resp["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return resp


def _font():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for p in FONT_CANDIDATES:
        if Path(p).exists():
            if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("DejaVu", p))
            return "DejaVu"
    return "Helvetica"


def pdf_response(report, org_name, filename):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    font = _font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm, title=report["title"])
    h = ParagraphStyle("h", fontName=font, fontSize=14, leading=18, spaceAfter=4)
    sub = ParagraphStyle("s", fontName=font, fontSize=9, textColor=colors.HexColor("#5B6661"))
    cell = ParagraphStyle("c", fontName=font, fontSize=8, leading=10)
    head = ParagraphStyle("hc", parent=cell, textColor=colors.white)
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # noqa: E731
    data = [[Paragraph(esc(c), head) for c in report["columns"]]]
    data += [[Paragraph(esc(v), cell) for v in r] for r in report["rows"]]
    if len(data) == 1:
        data.append([Paragraph("Ma'lumot yo'q", cell)] + [""] * (len(report["columns"]) - 1))
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17493F")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDE3DE")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6F3")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    doc.build([Paragraph(esc(report["title"]), h), Paragraph(esc(org_name) + " · SmartLibrary", sub),
               Spacer(1, 6), t])
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
    return resp
