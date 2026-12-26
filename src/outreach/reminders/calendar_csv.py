"""reminders.csv in Google Calendar's import format, for the next 7 days."""
import csv
import datetime as dt

from .. import config
from ..people.status import next_action

FIELDS = ['Subject', 'Start Date', 'Start Time', 'End Date', 'End Time', 'All Day Event', 'Description']


def _event(day, subject, description='', start=None, minutes=30):
    row = {'Subject': subject, 'Start Date': day.strftime('%m/%d/%Y'), 'End Date': day.strftime('%m/%d/%Y'),
           'Description': description, 'Start Time': '', 'End Time': '', 'All Day Event': 'True'}
    if start:
        begin = dt.datetime.combine(day, dt.time.fromisoformat(start))
        row.update({'Start Time': begin.strftime('%I:%M %p'), 'All Day Event': 'False',
                    'End Time': (begin + dt.timedelta(minutes=minutes)).strftime('%I:%M %p')})
    return row


def _extra(path):
    """Your own dated reminders: date,subject,description."""
    if not path.exists():
        return []
    with open(path, encoding='utf-8-sig', newline='') as f:
        return [(dt.date.fromisoformat(r['date']), r['subject'], r['description']) for r in csv.DictReader(f)]


def due_list(people, until):
    """[(date, action, person)] for everything that falls due by `until`."""
    out = []
    for p in people:
        action, on = next_action(p['status'], p['last'], p['outcome'], p.get('remind'), p.get('first_sent'))
        if action and on <= until:
            out.append((on, 'Follow-up 1' if action == 'Reminder' else action, p))
    out.sort(key=lambda x: (x[1] != 'Open door check-in', x[0], x[2]['name']))
    return out


def events(people, today, plan):
    """plan: the rows of outreach_plan.csv; each sitting lists who to write to."""
    start = max(today, config.ROUTINE_START)
    days = [start + dt.timedelta(days=i) for i in range(7)]
    out = []
    for day in days:
        if day.weekday() >= 5:
            continue
        today_rows = [r for r in plan if r['Date'] == day.isoformat()]
        for number, time in enumerate(config.SITTINGS, 1):
            sitting = [r for r in today_rows if r['Time'] == time]
            lines = [f"{r['Type']}: {r['Name']} ({r['Company']}) {r['Profile']}"
                     + (f" [CV {r['Resume file']}]" if r['Resume file'] else '') for r in sitting]
            out.append(_event(day, f'LinkedIn: send {len(sitting) or 10} messages (sitting {number} of '
                              f'{len(config.SITTINGS)})',
                              'Open the Today sheet. About 2 minutes between messages. Stop at any warning.\n'
                              + '\n'.join(lines), time))
        if day.weekday() == 4:
            out.append(_event(day, 'LinkedIn: weekly review', 'Update Status and Outcome, check the Dashboard, '
                              'copy your connections page into data/inbox/ and import the new reminders.', '17:30'))
    out += [_event(day, subject, text) for day, subject, text in _extra(config.EXTRA_REMINDERS) if day >= today]
    month = (days[0].replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    out.append(_event(month, 'LinkedIn: request a new data export',
                      'Request the complete archive, then drop the zip into data/inbox/.'))
    return out


def write(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
