"""Read the old grouped workbook and the previous build."""
import datetime as dt

import openpyxl

from .export import url_key

# round-1 column name -> current one
RENAMED = {'Profile': 'LinkedIn URL', 'Last message': 'Date Contacted'}


def _table(ws, header_row=1):
    rows = ws.iter_rows(min_row=header_row, values_only=True)
    head = next(rows, ())
    return [dict(zip(head, ('' if v is None else v for v in row))) for row in rows]


def old_tracker(path):
    """url -> row of the old 'All Connections' sheet."""
    if not path.exists():
        return {}
    wb = openpyxl.load_workbook(path, read_only=True)
    return {url_key(r['LinkedIn URL']): r for r in _table(wb['All Connections']) if r['LinkedIn URL']}


def as_date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def previous_build(path, round_one=None):
    """What you may have edited: people rows, templates and settings."""
    empty = {'people': {}, 'templates': {}, 'settings': {}}
    source = path if path.exists() else round_one
    if not source or not source.exists():
        return empty
    wb = openpyxl.load_workbook(source, read_only=True)
    sheet = 'All Connections' if source == path else 'People'
    people = {}
    for row in _table(wb[sheet]):
        if sheet == 'People':
            row = {RENAMED.get(k, k): v for k, v in row.items()}
        if row.get('LinkedIn URL'):
            row['Last message'] = row.get('Date Contacted', '')
            people[url_key(row['LinkedIn URL'])] = row
    templates = {r['Key']: r['Message'] for r in _table(wb['Templates']) if r['Key']}
    settings = {r['Setting']: r['Value'] for r in _table(wb['Settings']) if r['Setting']}
    return {'people': people, 'templates': templates, 'settings': settings}
