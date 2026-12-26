"""Shared cell styling and safe writing."""
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEAD_FILL = PatternFill('solid', fgColor='1F4E78')
HEAD_FONT = Font(color='FFFFFF', bold=True)
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14, color='1F4E78')
LINK = Font(color='0563C1', underline='single')
WRAP = Alignment(wrap_text=True, vertical='top')
TOP = Alignment(vertical='top')


def fill(color):
    return PatternFill('solid', fgColor=color, bgColor=color)


def put(ws, row, col, value):
    """Write data. Text from LinkedIn is never allowed to become a formula."""
    if isinstance(value, str):
        value = ILLEGAL_CHARACTERS_RE.sub('', value)[:32000]
    cell = ws.cell(row=row, column=col, value=value)
    if isinstance(value, str) and value.startswith('='):
        cell.data_type = 's'
    return cell


def header(ws, names, widths, row=1, freeze=True):
    for i, (name, width) in enumerate(zip(names, widths), 1):
        cell = ws.cell(row=row, column=i, value=name)
        cell.font, cell.fill, cell.alignment = HEAD_FONT, HEAD_FILL, TOP
        ws.column_dimensions[get_column_letter(i)].width = width
    if freeze:
        ws.freeze_panes = ws.cell(row=row + 1, column=2)


def link(cell, url):
    if url:
        cell.hyperlink, cell.font = url, LINK


def dropdown(ws, cells, options):
    dv = DataValidation(type='list', formula1='"%s"' % ','.join(options), allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(cells)


def tidy_chart(chart, horizontal=False):
    """One colour per series, nothing drawn over the plot, value axis below horizontal bars."""
    chart.varyColors = False
    if chart.title is not None:
        chart.title.overlay = False
    if len(chart.series) < 2:
        chart.legend = None
    else:
        chart.legend.position = 'b'
        chart.legend.overlay = False
    chart.x_axis.delete = chart.y_axis.delete = False
    chart.x_axis.tickLblSkip = 1      # every category gets its label
    if horizontal:
        chart.x_axis.scaling.orientation = 'maxMin'
        chart.y_axis.crosses = 'max'
