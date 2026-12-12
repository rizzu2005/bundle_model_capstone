"""Files downloaded from the prediction history."""

import csv
from datetime import date
from io import BytesIO, StringIO
from textwrap import wrap

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


HEADERS = ("Tanggal", "Siklus", "Hari", "Penjualan (kg)", "Omzet", "Catatan")
XLSX_MIMETYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def export_rows(sales):
    for sale in sales:
        revenue = sale.get("revenue")
        yield (
            sale.get("date"), sale["cycleName"], f"Hari {sale['day']}", sale["kg"],
            revenue if revenue is not None else sale["kg"] * 43000, sale.get("note") or "",
        )


def csv_report(rows):
    stream = StringIO(newline="")
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
    writer.writerow(HEADERS)
    writer.writerows(rows)
    return BytesIO(stream.getvalue().encode("utf-8-sig"))


def excel_report(rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Riwayat Penjualan"
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
    sheet.row_dimensions[1].height = 23

    green = PatternFill("solid", fgColor="0D7344")
    stripes = (PatternFill("solid", fgColor="FFFFFF"), PatternFill("solid", fgColor="EDF7F0"))
    edge = Side(style="thin", color="D6E7DB")
    border = Border(left=edge, right=edge, top=edge, bottom=edge)
    heading_font = Font(name="Calibri", size=11, color="FFFFFF", bold=True)
    data_font = Font(name="Calibri", size=11, color="17261E")
    widths = [15, 18, 12, 19, 20, 23]
    for column, title in enumerate(HEADERS, start=1):
        cell = sheet.cell(1, column, title)
        cell.fill, cell.font, cell.border = green, heading_font, border
        cell.alignment = Alignment(vertical="center")

    for row_number, row in enumerate(rows, start=2):
        sold_on, cycle, day, weight, revenue, note = row
        try:
            sold_on = date.fromisoformat(sold_on) if sold_on else None
        except ValueError:
            pass  # Preserve a non-ISO date from an older imported snapshot.
        values = (sold_on, cycle, day, weight, revenue, note)
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row_number, column, value)
            if isinstance(value, str):
                cell.data_type = "s"
            cell.fill, cell.font, cell.border = stripes[row_number % 2], data_font, border
            cell.alignment = Alignment(vertical="top" if column == 6 else "center", wrap_text=column in (2, 6))
        sheet.cell(row_number, 1).number_format = "dd/mm/yyyy"
        sheet.cell(row_number, 4).number_format = '#,##0.000" kg"' if weight % 1 else '#,##0" kg"'
        sheet.cell(row_number, 5).number_format = '"Rp "#,##0.00' if revenue % 1 else '"Rp "#,##0'
        for index in (1, 3, 4, 5):
            length = max((len(line) for line in str(values[index]).splitlines()), default=0)
            widths[index] = max(widths[index], length + (6 if index in (3, 4) else 3))

    widths[1] = min(widths[1], 34)
    widths[5] = min(widths[5], 64)
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    for row_number in range(2, sheet.max_row + 1):
        lines = max(
            sum(max(1, len(wrap(line, width=widths[column - 1] - 3))) for line in
                str(sheet.cell(row_number, column).value or "").split("\n"))
            for column in (2, 6)
        )
        sheet.row_dimensions[row_number].height = min(409, max(18, lines * 15 + 3))
    sheet.auto_filter.ref = sheet.dimensions

    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream
