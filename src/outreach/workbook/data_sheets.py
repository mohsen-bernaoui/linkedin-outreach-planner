"""One tab per CSV of your exports, plus an index. Values are text, never formulas."""
import re

from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from ..ingest.export import url_key
from .people_sheet import COL, SHEET
from .style import HEAD_FILL, HEAD_FONT, LINK, TITLE, header, link, put

CELL_LIMIT = 32000
URL_COLUMNS = re.compile(r'url|link|profile', re.I)


def title(name, taken):
    short = re.sub(r'[\[\]:*?/\\]', ' ', 'D ' + name.replace('_', ' '))[:31].strip()
    number = 2
    while short.lower() in taken:
        short = f'{short[:28]} {number}'
        number += 1
    taken.add(short.lower())
    return short


def person_columns(table):
    """Columns that hold a profile URL of someone, used to point at their row."""
    return [i for i, name in enumerate(table.header) if URL_COLUMNS.search(name)]


def build(wb, tables, people):
    """Returns the tab names, index first."""
    rows_by_key = {p['key']: row for row, p in enumerate(people, 2)}
    index = wb.create_sheet('Data index')
    index['A1'] = 'Every CSV of your exports. Private files included: check before you share this workbook.'
    index['A1'].font = TITLE
    header(index, ['Tab', 'File', 'Rows', 'Export', 'Export date', 'Cells cut at 32,000 characters'],
           [34, 44, 9, 46, 13, 30], row=2)
    taken = {s.lower() for s in wb.sheetnames}
    names = ['Data index']
    for number, table in enumerate(tables, 3):
        name = title(table.name, taken)
        names.append(name)
        ws = wb.create_sheet(name)
        profile_columns = person_columns(table)
        linked = bool(profile_columns) and table.name.lower() != 'connections'
        columns = [*table.header, *(['Open person'] if linked else [])]
        for i, label in enumerate(columns, 1):
            cell = ws.cell(1, i)
            put(ws, 1, i, label)
            cell.font, cell.fill = HEAD_FONT, HEAD_FILL
            longest = max((len(r[i - 1]) for r in table.rows[:200] if i - 1 < len(r)), default=10)
            ws.column_dimensions[get_column_letter(i)].width = max(10, min(longest + 2, 60))
        ws.freeze_panes = 'A2'
        cut = 0
        for r, values in enumerate(table.rows, 2):
            for i, value in enumerate(values[:len(table.header)], 1):
                if not value:
                    continue
                cut += len(value) > CELL_LIMIT
                cell = put(ws, r, i, value)
                if value.startswith('http') and len(value) < 2000 and ' ' not in value:
                    link(cell, value)
            if linked:
                for i in profile_columns:
                    for url in (values[i].split(',') if i < len(values) else []):
                        row = rows_by_key.get(url_key(url))
                        if row and '/in/' in url:
                            cell = ws.cell(r, len(columns))
                            cell.hyperlink = f"#{SHEET}!A{row}"
                            cell.value, cell.font = people[row - 2]['name'], LINK
                            break
                    if ws.cell(r, len(columns)).value:
                        break
        if columns:
            ws.auto_filter.ref = f'A1:{get_column_letter(len(columns))}{max(len(table.rows) + 1, 2)}'
        for i, value in enumerate((name, f'{table.name}.csv', len(table.rows), table.source,
                                   table.date, cut or ''), 1):
            cell = put(index, number, i, value)
            if i == 5:
                cell.number_format = 'yyyy-mm-dd'
        index.cell(number, 1).hyperlink = f"#'{name}'!A1"
        index.cell(number, 1).font = Font(color='0563C1', underline='single')
    return names
