"""A calendar file with alarms, for when the app is closed."""
import datetime as dt


def _text(value):
    return str(value).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def _fold(line):
    """The format allows 75 bytes a line."""
    out, part = [], ''
    for char in line:
        if len((part + char).encode()) > 73:
            out.append(part)
            part = ' '
        part += char
    return [*out, part]


def calendar(events):
    """events: rows of calendar_csv.events()."""
    stamp = dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%SZ')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//outreach//EN']
    for number, e in enumerate(events):
        day = dt.datetime.strptime(e['Start Date'], '%m/%d/%Y').date()
        lines += ['BEGIN:VEVENT', f'UID:{day:%Y%m%d}-{number}@outreach', f'DTSTAMP:{stamp}',
                  f"SUMMARY:{_text(e['Subject'])}", f"DESCRIPTION:{_text(e['Description'])}"]
        if e['Start Time']:
            start, end = (dt.datetime.combine(day, dt.datetime.strptime(e[k], '%I:%M %p').time())
                          for k in ('Start Time', 'End Time'))
            lines += [f'DTSTART:{start:%Y%m%dT%H%M%S}', f'DTEND:{end:%Y%m%dT%H%M%S}']
        else:
            lines += [f'DTSTART;VALUE=DATE:{day:%Y%m%d}', f'DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}']
        lines += ['BEGIN:VALARM', 'ACTION:DISPLAY', f"DESCRIPTION:{_text(e['Subject'])}",
                  'TRIGGER:-PT5M' if e['Start Time'] else 'TRIGGER:PT9H', 'END:VALARM', 'END:VEVENT']
    lines.append('END:VCALENDAR')
    return '\r\n'.join(part for line in lines for part in _fold(line)) + '\r\n'
