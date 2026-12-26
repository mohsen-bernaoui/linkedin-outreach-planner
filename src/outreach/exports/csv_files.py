"""The CSV files in output/csv/."""
import csv
import re

from .. import config
from ..ingest.export import url_key
from ..people.score import company_key
from ..workbook.reference_sheets import NEXT_STEP, contacts_by_company, job_rows

NUMBERLIKE = re.compile(r'^[+-][\d\s().,-]*$')


def safe(value):
    """A spreadsheet must not run text from LinkedIn as a formula."""
    if isinstance(value, str) and value[:1] in ('=', '@', '+', '-', '\t') and not NUMBERLIKE.match(value):
        return "'" + value
    return '' if value is None else value


def write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f)
        out.writerow([safe(v) for v in header])
        out.writerows([[safe(v) for v in row] for row in rows])


def records(path, fields, rows):
    write(path, fields, [[row.get(f) for f in fields] for row in rows])


CONNECTION_FIELDS = ('name', 'first', 'company', 'position', 'group', 'group_priority', 'role', 'segment', 'tier',
                     'lang', 'seniority', 'confidence', 'email', 'url', 'connected', 'new', 'status', 'last',
                     'outcome', 'notes', 'resume_sent', 'resume', 'base_type', 'why_first', 'headline',
                     'title_source', 'location')
PLAN_FIELDS = ('Date', 'Time', 'Name', 'Company', 'Position', 'Group', 'Priority', 'Role', 'Type', 'Language',
               'Message', 'Resume file', 'Profile', 'Why first')


def write_all(data, plan, tables, folder=config.CSV_DIR):
    people = [p for p in data['people'] if p['group']]
    records(folder / 'outreach_plan.csv', PLAN_FIELDS, plan)
    records(folder / 'connections.csv', CONNECTION_FIELDS, people)

    contacts = contacts_by_company(data)
    applied = {}
    for a in data['applications']:
        applied[company_key(a['company'])] = applied.get(company_key(a['company']), 0) + 1
    write(folder / 'companies.csv',
          ['Company', 'Contacts', 'Recruiters', 'Hiring managers', 'Developers', 'Messaged', 'Replies',
           'You applied', 'Best contact', 'Best contact profile'],
          [[group[0]['company'], len(group), sum(p['segment'] == 'Recruiter' for p in group),
            sum(p['segment'] == 'Hiring manager' for p in group), sum(p['segment'] == 'Developer' for p in group),
            sum(p['status'] not in config.NOT_SENT for p in group), sum(bool(p['outcome']) for p in group),
            applied.get(key, 0), group[0]['name'], group[0]['url']]
           for key, group in sorted(contacts.items(), key=lambda kv: (-len(kv[1]), kv[0]))])

    jobs = job_rows(data)
    records(folder / 'jobs.csv', ('fit', 'source', 'title', 'company', 'location', 'posted', 'level', 'flags',
                                  'skills', 'resume', 'url', 'poster', 'poster_url'), jobs)

    rows = []
    for a in data['applications']:
        there = contacts.get(company_key(a['company']), [])
        best = there[0] if there else {}
        rows.append([a['date'], a['company'], a['title'], a['resume'], a['url'], len(there), best.get('name'),
                     best.get('url'), best.get('status'), best.get('outcome')])
    write(folder / 'applications.csv',
          ['Applied on', 'Company', 'Job title', 'Resume used', 'Job link', 'Contacts there', 'Best contact',
           'Profile', 'Their status', 'Their outcome'], rows)

    where = {p['key']: p for p in data['people']}
    rows = []
    for c in sorted((c for c in data['conversations'] if c.replied and c.started >= config.CAMPAIGN_START),
                    key=lambda c: c.started):
        p = where.get(url_key(c.other_url), {})
        rows.append([p.get('name') or c.other_name, p.get('company'), p.get('position'), c.started, p.get('outcome'),
                     NEXT_STEP.get(p.get('outcome'), ''), c.reply_text(), 'yes' if c.waiting_on_me else '',
                     c.other_url])
    write(folder / 'replies.csv', ['Name', 'Company', 'Position', 'Sent on', 'Outcome', 'Next step', 'Their reply',
                                   'Waiting on you', 'Profile'], rows)

    records(folder / 'missing_titles.csv', ('name', 'company', 'position', 'connected', 'url'),
            sorted((p for p in people if not p['position'] or not p['company']),
                   key=lambda p: (bool(p['position']), p['name'])))

    for table in tables:
        write(folder / 'export' / f'{table.name}.csv', table.header, table.rows)
