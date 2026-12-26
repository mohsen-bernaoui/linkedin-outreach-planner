"""`build`: write the workbook, the CSV files, reminders.csv and report.md."""
import datetime as dt
import json
import shutil
import uuid
from collections import Counter

from openpyxl import Workbook

from .. import config
from ..exports import csv_files
from ..exports.plan import schedule
from ..ingest import export_files
from ..jobs.flags import assess
from ..messages.render import load as load_templates
from ..reminders import calendar_csv
from ..resume.content import skill_texts
from . import charts, dashboard, data_sheets, people_sheet, queues, reference_sheets, settings_sheet, tabs


def read_json(path):
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding='utf-8'))


def open_in_excel():
    """Excel keeps a ~$ file next to a workbook while it is open."""
    return (config.WORKBOOK.parent / f'~${config.WORKBOOK.name}').exists()


def backup():
    if not config.WORKBOOK.exists():
        return
    folder = config.OUTPUT / 'backups'
    folder.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    shutil.copy2(config.WORKBOOK, folder / f'{config.WORKBOOK.stem}-{stamp}.xlsx')
    for old in sorted(folder.glob(f'{config.WORKBOOK.stem}-*.xlsx'))[:-config.BACKUPS_KEPT]:
        old.unlink()


def report(data, events, plan):
    """What you sent and what came back, by job group."""
    people = data['people']
    sent = [p for p in people if p['status'] not in config.NOT_SENT]
    lines = ['# Build report', '', f"- Export: {data['folder'].name}",
             f"- Connections: {len(data['connections'])}", f"- New since the old tracker: {data['stats']['new']}",
             f"- Messaged: {len(sent)}", f"- Replies: {sum(1 for p in people if p['outcome'])}",
             f"- Applications on record: {len(data['applications'])}", f"- Jobs: {len(data['jobs'])}",
             f"- Messages planned (4 weeks): {len(plan)}", f"- Reminders: {len(events)}", '',
             '## By job group', '', '| Group | Connections | New | A | Messaged | Replies | Door open |',
             '|---|---|---|---|---|---|---|']
    groups = Counter(p['group'] for p in people if p['group'])
    for group, total in groups.most_common():
        inside = [p for p in people if p['group'] == group]
        lines.append(f"| {group} | {total} | {sum(p['new'] for p in inside)} | "
                     f"{sum(p['group_priority'] == 'A' for p in inside)} | "
                     f"{sum(p['status'] not in config.NOT_SENT for p in inside)} | "
                     f"{sum(bool(p['outcome']) for p in inside)} | "
                     f"{sum(p['outcome'] in config.POSITIVE for p in inside)} |")
    outcomes = Counter(p['outcome'] for p in people if p['outcome'])
    lines += ['', '## Replies', '', *(f'- {name}: {count}' for name, count in outcomes.most_common()), '',
              '## Where titles came from', '']
    lines += [f'- {name}: {count}' for name, count in Counter(data['stats']['title_sources'].values()).most_common()]
    lines.append(f"- still no title: {sum(1 for p in people if p['group'] and not p['position'])}")
    return '\n'.join(lines) + '\n'


def build_workbook(data, tables, previous):
    wb = Workbook()
    wb.remove(wb.active)
    last = people_sheet.build(wb, data['people'])
    dashboard.build(wb, data, last)
    queue_last = queues.build_queue(wb, data['people'])
    queues.build_today(wb, last, queue_last)
    queues.build_followups(wb)
    reference_sheets.replies(wb, data)
    job_rows = reference_sheets.jobs(wb, data)
    reference_sheets.applications(wb, data)
    reference_sheets.companies(wb, data, last)
    charts.build(wb, data, last, job_rows, *skill_texts(config.RESUME_CONTENT))
    settings_sheet.build_templates(wb, load_templates(previous['templates']))
    reference_sheets.playbook(wb, config.PLAYBOOK)
    settings_sheet.build_settings(wb, previous['settings'])
    old_tabs = tabs.build(wb, data)
    data_tabs = data_sheets.build(wb, tables, data['people'])
    order = ['Dashboard', 'Today', 'All Connections', 'Overview', *old_tabs, 'Follow-ups', 'Replies', 'Jobs',
             'Applications', 'Companies', 'Analytics', 'Templates', 'Playbook', 'Settings', *data_tabs, 'Queue']
    wb._sheets = [wb[name] for name in order]
    wb.active = 0
    return wb


def main():
    from ..service.build import load as load_data    # the service reads this module, so import late

    config.OUTPUT.mkdir(parents=True, exist_ok=True)
    if open_in_excel():
        raise SystemExit(f'Close {config.WORKBOOK.name} in Excel, then build again.')
    data = load_data([assess(job) for job in read_json(config.JOBS)])
    previous = data['previous']
    tables = export_files.tables(data['folder'])
    backup()

    wb = build_workbook(data, tables, previous)
    # Saved beside it and swapped in, so you can never open a half-written workbook.
    partial = config.WORKBOOK.with_suffix(f'.{uuid.uuid4().hex[:8]}.tmp')    # a manual build can overlap the watcher
    try:
        wb.save(partial)
        partial.replace(config.WORKBOOK)
    except PermissionError:
        raise SystemExit(f'Close {config.WORKBOOK.name} in Excel, then build again.')
    finally:
        partial.unlink(missing_ok=True)

    plan = schedule(data['people'], data['today'], load_templates(previous['templates']))
    csv_files.write_all(data, plan, tables)
    events = calendar_csv.events(data['people'], data['today'], plan)
    calendar_csv.write(config.REMINDERS, events)
    calendar_csv.write(config.CSV_DIR / 'reminders.csv', events)
    text = report(data, events, plan)
    config.REPORT.write_text(text, encoding='utf-8')
    print(text)
