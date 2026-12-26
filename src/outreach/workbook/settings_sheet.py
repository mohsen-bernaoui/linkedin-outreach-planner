"""Numbers you can change in Excel, and the Templates sheet."""
from .. import config
from .style import WRAP, header, put

# name -> (row on the Settings sheet, default)
CELLS = {'Daily limit': 2, 'Follow-up slots after week 1': 3, 'Week 1 ends': 4, 'Days to follow-up 1': 5,
         'Days to last note': 6, 'Routine starts': 7}
MIX_FIRST_ROW = 10
MIX = f'Settings!$B${MIX_FIRST_ROW}:$B${MIX_FIRST_ROW + len(config.MIX) - 1}'


def ref(name):
    return f'Settings!$B${CELLS[name]}'


def build_settings(wb, previous):
    ws = wb.create_sheet('Settings')
    header(ws, ['Setting', 'Value'], [34, 18])
    defaults = {'Daily limit': config.DAILY_LIMIT, 'Follow-up slots after week 1': config.FOLLOWUP_SLOTS_LATER,
                'Week 1 ends': config.FIRST_WEEK_END, 'Days to follow-up 1': config.FOLLOWUP_1_DAYS,
                'Days to last note': config.FOLLOWUP_2_DAYS, 'Routine starts': config.ROUTINE_START}
    for name, row in CELLS.items():
        put(ws, row, 1, name)
        cell = put(ws, row, 2, previous.get(name) or defaults[name])
        if name in ('Week 1 ends', 'Routine starts'):
            cell.number_format = 'yyyy-mm-dd'
    put(ws, MIX_FIRST_ROW - 1, 1, 'Order of new messages (repeats every 10)')
    for i, seg in enumerate(config.MIX):
        put(ws, MIX_FIRST_ROW + i, 1, f'Slot {i + 1}')
        put(ws, MIX_FIRST_ROW + i, 2, previous.get(f'Slot {i + 1}') or seg)


def build_templates(wb, templates):
    ws = wb.create_sheet('Templates')
    header(ws, ['Key', 'Type', 'Language', 'Message', 'Words'], [26, 20, 10, 110, 8])
    for row, (key, text) in enumerate(templates.items(), 2):
        kind, lang = key.split('|')
        for col, value in enumerate((key, kind, lang), 1):
            put(ws, row, col, value)
        put(ws, row, 4, text).alignment = WRAP
        ws.cell(row, 5, f'=LEN(TRIM(D{row}))-LEN(SUBSTITUTE(D{row}," ",""))+1')
        ws.row_dimensions[row].height = 62
