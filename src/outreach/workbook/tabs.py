"""The tabs of your old workbook, with the same columns, reading All Connections."""
from openpyxl.styles import Font

from ..people.rules import ORDER, SHORT
from .classic import write_overview
from .people_sheet import COL, COLUMNS, SHEET
from .style import LINK, header, link, put

OLD = COLUMNS[:19]
LIVE = ('Status', 'Date Contacted', 'Notes')
MESSAGED = ('Sent', 'Followed up', 'Last note sent', 'Replied', 'Checked in', 'Applied', 'Meeting', 'Closed')
REPLIED = ('Replied', 'Checked in', 'Meeting', 'Closed')


def contact_tab(wb, title, rows):
    ws = wb.create_sheet(title)
    header(ws, [n for n, _, _ in OLD] + ['Row'], [w for _, w, _ in OLD] + [7])
    for number, p in enumerate(rows, 2):
        found = f'$T{number}'
        url = f'{SHEET}!${COL["LinkedIn URL"]}:${COL["LinkedIn URL"]}'
        ws.cell(number, 20, f'=IFERROR(MATCH($H{number},{url},0),"")')
        ws.cell(number, 1, f'=IF({found}="","",HYPERLINK("#{SHEET}!A"&{found},INDEX({SHEET}!$A:$A,{found})&""))')
        ws.cell(number, 1).font = LINK
        for i, (name, _, key) in enumerate(OLD[1:], 2):
            if name in LIVE:
                source = f'INDEX({SHEET}!${COL[name]}:${COL[name]},{found})'
                cell = ws.cell(number, i, f'=IF({found}="","",IF({source}="","",{source}))')
                if name == 'Date Contacted':
                    cell.number_format = 'yyyy-mm-dd'
                continue
            value = p[key]
            if value in ('', None):
                continue
            cell = put(ws, number, i, value)
            if key == 'connected':
                cell.number_format = 'DD MMM YYYY'
            if key == 'url':
                link(cell, value)
            if key == 'email':
                link(cell, 'mailto:' + value)
    for name in ('Auto Group', 'Auto Priority'):
        ws.column_dimensions[COL[name]].hidden = True
    ws.auto_filter.ref = f'A1:Q{max(len(rows) + 1, 2)}'


def overview(wb, stats, new_people):
    ws = wb.create_sheet('Overview')
    write_overview(ws, stats, (f'{new_people:,} of these are new since your old tracker.',
                               'Every tab reads All Connections: edit Status, Date Contacted and Notes there only.'))
    status = f'{SHEET}!$J:$J'
    for number in range(7, 7 + len(ORDER)):
        in_group = f'{SHEET}!$D:$D,$A{number},{status}'
        for column, statuses in (('G', MESSAGED), ('H', REPLIED)):
            ws[f'{column}{number}'] = '=' + '+'.join(f'COUNTIFS({in_group},"{s}")' for s in statuses)
    ws['A4'] = 'Edit only in "All Connections" (orange headers). This table counts from that tab.'
    ws['A4'].font = Font(name='Arial', size=10, italic=True)


def build(wb, data):
    people = [p for p in data['people'] if p['group']]     # connections, in group/priority/date order
    stats = {**data['stats'], 'raw': data['stats']['raw'], 'kept': data['stats']['kept']}
    overview(wb, stats, data['stats']['new'])
    emails = sorted((p for p in people if p['email']), key=lambda p: p['group_priority'])
    contact_tab(wb, 'Email List', emails)
    contact_tab(wb, 'Priority A', [p for p in people if p['group_priority'] == 'A'])
    contact_tab(wb, 'To Review', [p for p in people if p['confidence'] != 'High'])
    for group in ORDER:
        contact_tab(wb, SHORT[group], [p for p in people if p['group'] == group])
    return ['Email List', 'Priority A', 'To Review', *(SHORT[g] for g in ORDER)]
