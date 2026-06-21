"""Shared helpers for Excel and PDF exports."""
import io

from django.http import HttpResponse
from django.template.loader import render_to_string

MONTH_NAMES = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

STATUS_LABELS = {
    "hadir": "Hadir",
    "telat": "Telat",
    "cuti": "Cuti",
    "izin": "Izin",
    "sakit": "Sakit",
    "alpha": "Alpha",
}

DAY_NAMES = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def bulan_id(month_int):
    return MONTH_NAMES[int(month_int)]


def excel_response(filename):
    """Return an HttpResponse pre-configured for xlsx download."""
    resp = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def pdf_response(filename):
    """Return an HttpResponse pre-configured for pdf download."""
    resp = HttpResponse(content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def render_pdf(template_name, context, response):
    """Render a Django template to PDF via xhtml2pdf, write into response."""
    from xhtml2pdf import pisa
    html = render_to_string(template_name, context)
    pisa.CreatePDF(io.StringIO(html), dest=response)
    return response


def style_header_row(ws, row, bold=True, bg="4F81BD", fg="FFFFFF"):
    """Bold + coloured header cells for openpyxl."""
    from openpyxl.styles import Alignment, Font, PatternFill
    fill = PatternFill("solid", fgColor=bg)
    font = Font(bold=bold, color=fg)
    for cell in ws[row]:
        cell.font = font
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center")


def set_col_widths(ws, widths):
    """widths: list of (col_letter, width) tuples."""
    for col, w in widths:
        ws.column_dimensions[col].width = w
