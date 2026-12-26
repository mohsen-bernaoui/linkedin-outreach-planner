"""First import only: carry over what you typed in the workbook, and your own reminders."""
import csv
import datetime as dt

from .. import config
from ..ingest import tracker
from ..messages.render import load as load_templates
from ..people.status import as_day
from ..service import limits
from . import store
from .models import PersonEdit, Reminder, Template

# Added to your reminders on the first import.
TODOS = ('Read the message templates and make them yours before the first send',)
TEXTS = (('Notes', 'notes'), ('Resume sent', 'resume_sent'), ('Skill 1', 'skill1'), ('Skill 2', 'skill2'),
         ('Project', 'project'))
SETTING_NAMES = {'Daily limit': 'daily_limit', 'Follow-up slots after week 1': 'followup_slots_later',
                 'Week 1 ends': 'first_week_end', 'Days to follow-up 1': 'followup_1_days',
                 'Days to last note': 'followup_2_days', 'Routine starts': 'routine_start'}


def fields_from_row(row, p):
    """Only what differs from the facts, so later imports can still move those forward."""
    out = {}
    if row.get('Status') and row['Status'] != p['status']:
        out.update(status=row['Status'], auto_status=row.get('Auto status') or p['status'])
    last = as_day(row.get('Date Contacted'))
    if last and last != p['last']:
        out['last'] = last.isoformat()
    if row.get('Outcome') and row['Outcome'] != p['outcome']:
        out['outcome'] = row['Outcome']
    for column, name in TEXTS:
        if row.get(column) and str(row[column]) != str(p[name]):
            out[name] = str(row[column])
    # A blank cell is not a choice: an old build left these blank and hid data/followups.csv.
    if as_day(row.get('Remind on')) and as_day(row['Remind on']) != p['remind']:
        out['remind'] = store.jsonable(as_day(row['Remind on']))
    if row.get('Draft reply') and str(row['Draft reply']) != str(p['draft']):
        out['draft'] = str(row['Draft reply'])
    if row.get('Language') in ('EN', 'FR') and row['Language'] != p['lang']:
        out['lang'] = row['Language']
    for column, name in (('Group', 'group'), ('Priority', 'group_priority')):
        if row.get(column) and row.get(f'Auto {column}') and row[column] != row[f'Auto {column}']:
            out[name] = row[column]
    return out


def from_files(s, records):
    previous = tracker.previous_build(config.WORKBOOK, config.PREVIOUS_WORKBOOK)
    by_key = {p['key']: p for p in records}
    carried = 0
    for key, row in previous['people'].items():
        p = by_key.get(key)
        fields = fields_from_row(row, p) if p else {}
        if fields and s.get(PersonEdit, key) is None:
            s.add(PersonEdit(key=key, fields=fields))
            carried += 1
    defaults = load_templates()
    for key, message in previous['templates'].items():
        if key in defaults and message and message != defaults[key]:
            s.merge(Template(key=key, message=message))
    for label, name in SETTING_NAMES.items():
        value = previous['settings'].get(label)
        if isinstance(value, dt.datetime):
            value = value.date()
        if value not in (None, '') and value != limits.DEFAULTS[name]:
            store.set_setting(s, name, store.jsonable(value))
    if config.EXTRA_REMINDERS.exists():
        with open(config.EXTRA_REMINDERS, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                s.add(Reminder(due=dt.date.fromisoformat(r['date']), title=r['subject'], notes=r['description']))
    for title in TODOS:
        s.add(Reminder(title=title))
    return carried
