"""Today and Follow-ups: live lists computed from All Connections (through the hidden Queue sheet)."""
from openpyxl.styles import Alignment

from .. import config
from .people_sheet import COL, SHEET
from .settings_sheet import MIX, ref
from .style import BOLD, LINK, TITLE, header, put

WRAP = Alignment(wrap_text=True, vertical='top')
NAMES = ['#', 'Do', 'Name', 'Company', 'Position', 'Lang', 'Message (copy this)', 'Resume to send', 'Why first',
         'Profile', 'Row']
WIDTHS = [5, 19, 24, 22, 30, 6, 84, 32, 24, 9, 7]
ROW = 'K'                                  # column of the All Connections row number

COUNTERS = ('first', *config.SEGMENTS)     # Queue columns E, F, ...
QUEUE_COL = dict(zip(COUNTERS, 'EFGHIJKL'))


def build_queue(wb, people):
    """One row per person with a segment, best first. Running counters say who is n-th still to contact."""
    ws = wb.create_sheet('Queue')
    header(ws, ['LinkedIn URL', 'Row', 'Segment', 'Waiting', *(f'n_{c}' for c in COUNTERS)],
           [40, 8, 16, 8] + [8] * len(COUNTERS))
    order = sorted((p for p in people if p['segment']),
                   key=lambda p: (not p['first_list'], p['group_priority'], config.SEGMENTS.index(p['segment']),
                                  p['order']))
    for row, p in enumerate(order, 2):
        put(ws, row, 1, p['url'])
        ws.cell(row, 2, f'=IFERROR(MATCH(A{row},{SHEET}!${COL["LinkedIn URL"]}:${COL["LinkedIn URL"]},0),"")')
        put(ws, row, 3, p['segment'])
        value = lambda name: f'INDEX({SHEET}!${COL[name]}:${COL[name]},B{row})'
        ws.cell(row, 4, f'=IF(B{row}="",0,IF(AND({value("Status")}="To contact",{value("Next action")}=""),1,0))')
        for name in COUNTERS:
            first = 1 if p['first_list'] else 0
            mine = first if name == 'first' else int(not first and p['segment'] == name)
            column = QUEUE_COL[name]
            ws[f'{column}{row}'] = f'=N({column}{row - 1})+IF(D{row}=1,{mine},0)'
    ws.sheet_state = 'hidden'
    return max(len(order) + 1, 2)


def _person_cells(ws, row):
    """Columns B..J pull the person whose All Connections row is in column K."""
    found = f'${ROW}{row}'
    for column, name in (('B', 'Message type'), ('D', 'Company'), ('E', 'Position'), ('F', 'Language'),
                         ('G', 'Message'), ('H', 'Resume to send'), ('I', 'Why first')):
        source = f'INDEX({SHEET}!${COL[name]}:${COL[name]},{found})'
        ws[f'{column}{row}'] = f'=IF({found}="","",{source}&"")'
        ws[f'{column}{row}'].alignment = WRAP
    ws[f'C{row}'] = (f'=IF({found}="","",HYPERLINK("#{SHEET}!A"&{found},INDEX({SHEET}!$A:$A,{found})&""))')
    url = f'INDEX({SHEET}!${COL["LinkedIn URL"]}:${COL["LinkedIn URL"]},{found})'
    ws[f'J{row}'] = f'=IF({found}="","",HYPERLINK({url},"open"))'
    ws[f'C{row}'].font = ws[f'J{row}'].font = LINK
    ws.row_dimensions[row].height = 75


def build_today(wb, last, queue_last, slots=60):
    ws = wb.create_sheet('Today')
    ws['A1'] = 'Today: send in three sittings of 10, about 2 minutes apart. Stop at any LinkedIn warning.'
    ws['A1'].font = TITLE
    ws['A2'] = ('After sending: click the name, set Status, press Ctrl+; in "Date Contacted", choose "Resume sent". '
                'The list then moves on.')

    def column(name):
        return f'{SHEET}!{COL[name]}2:{COL[name]}{last}'

    def queue(name):
        return f'Queue!${QUEUE_COL[name]}$1:${QUEUE_COL[name]}${queue_last}'

    cap = f'IF(TODAY()<={ref("Week 1 ends")},{ref("Daily limit")},{ref("Follow-up slots after week 1")})'
    for label_column, value_column, label, formula in (
            ('A', 'B', 'Sent today', f'COUNTIF({column("Date Contacted")},TODAY())'),
            ('C', 'D', 'Left today', f'MAX(0,{ref("Daily limit")}-B3)'),
            ('E', 'F', 'Follow-ups due', f'MAX({column("n_due")})')):
        ws[f'{label_column}3'] = label
        ws[f'{label_column}3'].font = BOLD
        ws[f'{value_column}3'] = f'={formula}'
    followups = f'MIN($F$3,{cap},$D$3)'
    ws['G3'] = f'="Follow-ups in this list: "&{followups}&".  Then companies you applied to, then the daily mix."'
    ws['H3'] = f'=MAX({queue("first")})'     # people in the "first" list still waiting
    ws['H3'].number_format = '"First list: "0'
    header(ws, NAMES, WIDTHS, row=4)
    for i in range(1, slots + 1):
        row = i + 4
        rest = f'({i}-{followups})'
        mixed = f'({rest}-$H$3)'
        position = f'(MOD({mixed}-1,10)+1)'
        segment = f'INDEX({MIX},{position})'
        nth = (f'INT(({mixed}-1)/10)*COUNTIF({MIX},{segment})'
               f'+COUNTIF(INDEX({MIX},1):INDEX({MIX},{position}),{segment})')
        by_due = f'MATCH({i},{SHEET}!${COL["n_due"]}:${COL["n_due"]},0)'
        by_first = f'INDEX(Queue!$B$1:$B${queue_last},MATCH({rest},{queue("first")},0))'
        counters = f'Queue!${QUEUE_COL[config.SEGMENTS[0]]}$1:${QUEUE_COL[config.SEGMENTS[-1]]}${queue_last}'
        titles = f'Queue!${QUEUE_COL[config.SEGMENTS[0]]}$1:${QUEUE_COL[config.SEGMENTS[-1]]}$1'
        by_mix = (f'INDEX(Queue!$B$1:$B${queue_last},MATCH({nth},INDEX({counters},0,'
                  f'MATCH("n_"&{segment},{titles},0)),0))')
        ws[f'A{row}'] = f'=IF({ROW}{row}="","",{i})'
        ws[f'{ROW}{row}'] = (f'=IF({i}>$D$3,"",IFERROR(IF({i}<={followups},{by_due},'
                             f'IF({rest}<=$H$3,{by_first},{by_mix})),""))')
        _person_cells(ws, row)
    ws.freeze_panes = 'D5'


def build_followups(wb, slots=300):
    ws = wb.create_sheet('Follow-ups')
    header(ws, NAMES, WIDTHS)
    for i in range(1, slots + 1):
        row = i + 1
        ws[f'A{row}'] = f'=IF({ROW}{row}="","",{i})'
        ws[f'{ROW}{row}'] = f'=IFERROR(MATCH({i},{SHEET}!${COL["n_due"]}:${COL["n_due"]},0),"")'
        _person_cells(ws, row)
