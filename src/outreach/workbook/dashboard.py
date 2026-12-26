"""Live counts from All Connections, plus facts from the export."""
from openpyxl.chart import BarChart, Reference

from .. import config
from ..analysis.summary import facts, pacing, weekly
from .people_sheet import SHEET, area as column_of
from .style import BOLD, HEAD_FILL, HEAD_FONT, TITLE, put, tidy_chart


def build(wb, data, last):
    ws = wb.create_sheet('Dashboard')
    for col, width in zip('ABCDEFG', (30, 14, 14, 16, 14, 14, 14)):
        ws.column_dimensions[col].width = width
    ws['A1'] = 'Outreach dashboard'
    ws['A1'].font = TITLE

    def area(name):
        return column_of(name, last)

    def head(row, names):
        for i, name in enumerate(names, 1):
            cell = ws.cell(row, i, name)
            cell.font, cell.fill = HEAD_FONT, HEAD_FILL

    status, outcome, seg, lang = area('Status'), area('Outcome'), area('Segment'), area('Language')

    def counts(*cond):
        """Formulas (messaged, replies, positive) restricted by (range, value) pairs."""
        extra = ''.join(f',{r},{v}' for r, v in cond)
        total = f'COUNTA({status})' if not cond else f'COUNTIFS({extra[1:]})'
        not_sent = '+'.join(f'COUNTIFS({status},"{s}"{extra})' for s in config.NOT_SENT)
        positive = '+'.join(f'COUNTIFS({outcome},"{o}"{extra})' for o in config.POSITIVE)
        return f'={total}-({not_sent})', f'=COUNTIFS({outcome},"?*"{extra})', f'={positive}'

    head(3, ['By segment', 'Messaged', 'Replies', 'Positive', 'Reply rate', 'Not yet messaged'])
    row = 4
    for name in (*config.SEGMENTS, 'Other'):
        cond = ((seg, f'"{name}"'),) if name != 'Other' else ((seg, '""'),)
        ws.cell(row, 1, name)
        for col, formula in enumerate(counts(*cond), 2):
            ws.cell(row, col, formula)
        ws.cell(row, 5, f'=IF(B{row}=0,"",C{row}/B{row})').number_format = '0%'
        if name != 'Other':
            ws.cell(row, 6, f'=COUNTIFS({seg},"{name}",{status},"To contact")')
        row += 1
    ws.cell(row, 1, 'Total').font = BOLD
    for col in 'BCDF':
        ws[f'{col}{row}'] = f'=SUM({col}4:{col}{row - 1})'
        ws[f'{col}{row}'].font = BOLD
    ws[f'E{row}'] = f'=IF(B{row}=0,"",C{row}/B{row})'
    ws[f'E{row}'].number_format = '0%'
    total_row = row

    chart = BarChart()
    chart.title, chart.height, chart.width = 'Messaged, replies and positive by segment', 7, 18
    chart.add_data(Reference(ws, min_col=2, max_col=4, min_row=3, max_row=total_row - 1), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=4, max_row=total_row - 1))
    tidy_chart(chart)
    ws.add_chart(chart, 'H3')

    row = total_row + 2
    head(row, ['Today', 'Count'])
    for label, formula in (('Sent today', f'=COUNTIF({area("Date Contacted")},TODAY())'),
                           ('Follow-ups due', f'=MAX({area("n_due")})'),
                           ('Waiting for a first reply', f'=COUNTIF({status},"Sent")+COUNTIF({status},"Followed up")'),
                           ('Meetings', f'=COUNTIF({status},"Meeting")')):
        row += 1
        ws.cell(row, 1, label)
        ws.cell(row, 2, formula)

    row += 2
    head(row, ['By language', 'Messaged', 'Replies', 'Positive'])
    for code in ('EN', 'FR'):
        row += 1
        ws.cell(row, 1, code)
        for col, formula in enumerate(counts((lang, f'"{code}"')), 2):
            ws.cell(row, col, formula)

    row += 2
    head(row, ['Replies by outcome', 'Count'])
    for name in config.OUTCOMES:
        row += 1
        ws.cell(row, 1, name)
        ws.cell(row, 2, f'=COUNTIF({outcome},"{name}")')

    for title, table in ((['From your export', 'Value'], facts(data)),
                         (['Week starting', 'First messages', 'Got a reply'], weekly(data)),
                         (['Busy sending days', 'Messages', 'Most in one hour'], pacing(data))):
        row += 2
        head(row, title)
        for values in table:
            row += 1
            for col, value in enumerate(values, 1):
                put(ws, row, col, value)
