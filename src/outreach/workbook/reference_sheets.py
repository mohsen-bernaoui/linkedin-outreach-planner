"""Replies, Jobs, Applications, Companies and Playbook."""
import tomllib
from collections import defaultdict

from .. import config
from ..ingest.export import url_key
from ..people.score import ROLES, company_key
from .people_sheet import COL, SHEET, area
from .style import BOLD, LINK, TITLE, WRAP, header, link, put

NEXT_STEP = {
    'Door open': 'Check in after two weeks', 'Apply on site': 'Apply with your CV', 'Referral': 'Contact the person named',
    'Interview': 'Prepare', 'No role now': 'Revisit in 3 months', 'Wrong person': 'Ask who hires developers',
    'Location/permit': 'Target remote or permit-friendly firms', 'German required': 'Only English-language roles',
    'Too junior': 'Target junior and mid roles', 'Thanks only': 'No action', 'Friend': 'No action',
    'Read it': f'Read and set the outcome in {SHEET}',
}
MATCH_LIMIT = 250          # Excel cannot MATCH a longer text


def _quoted(text):
    return str(text).replace('"', '""')


def live(ws, row, column, person, name):
    """A cell that follows the person in All Connections, wherever that row is now."""
    if not person or len(person['url']) > MATCH_LIMIT:
        return put(ws, row, column, person.get(name, '') if person else '')
    found = f'MATCH("{_quoted(person["url"])}",{SHEET}!${COL["LinkedIn URL"]}:${COL["LinkedIn URL"]},0)'
    value = f'INDEX({SHEET}!${COL[name]}:${COL[name]},{found})'
    return ws.cell(row, column, f'=IFERROR({value}&"","")')


def person_link(ws, row, column, person):
    """The person's name, jumping to their row in All Connections."""
    if not person:
        return None
    if len(person['url']) > MATCH_LIMIT:
        return put(ws, row, column, person['name'])
    name = _quoted(person['name'])[:200]
    found = f'MATCH("{_quoted(person["url"])}",{SHEET}!${COL["LinkedIn URL"]}:${COL["LinkedIn URL"]},0)'
    cell = ws.cell(row, column, f'=IFERROR(HYPERLINK("#{SHEET}!A"&{found},"{name}"),"{name}")')
    cell.font = LINK
    return cell


def contacts_by_company(data):
    order = list(ROLES)
    out = defaultdict(list)
    for p in data['people']:
        key = company_key(p['company'])
        if key and p['segment']:
            out[key].append(p)
    for people in out.values():
        people.sort(key=lambda p: (order.index(p['role']), p['group_priority'], p['name']))
    return out


def replies(wb, data):
    ws = wb.create_sheet('Replies')
    header(ws, ['Name', 'Company', 'Position', 'Sent on', 'Outcome', 'Status', 'Next step', 'Their reply',
                'Waiting on you', 'Profile'], [24, 22, 32, 11, 16, 13, 30, 90, 14, 40])
    where = {p['key']: p for p in data['people']}
    found = sorted((c for c in data['conversations'] if c.replied and c.started >= config.CAMPAIGN_START),
                   key=lambda c: c.started)
    lookup = ','.join(f'"{k}"' for k in NEXT_STEP), ','.join(f'"{_quoted(v)}"' for v in NEXT_STEP.values())
    for row, c in enumerate(found, 2):
        person = where.get(url_key(c.other_url))
        if person:
            person_link(ws, row, 1, person)
            live(ws, row, 5, person, 'Outcome')
            live(ws, row, 6, person, 'Status')
        else:
            put(ws, row, 1, c.other_name)
        put(ws, row, 2, person and person['company'])
        put(ws, row, 3, person and person['position'])
        put(ws, row, 4, c.started).number_format = 'yyyy-mm-dd'
        ws.cell(row, 7, f'=IFERROR(INDEX({{{lookup[1]}}},MATCH(E{row},{{{lookup[0]}}},0)),"")')
        put(ws, row, 8, c.reply_text()).alignment = WRAP
        put(ws, row, 9, 'yes' if c.waiting_on_me else '')
        link(put(ws, row, 10, c.other_url), c.other_url)
        ws.row_dimensions[row].height = 60
    ws.auto_filter.ref = f'A1:J{max(len(found) + 1, 2)}'


def jobs(wb, data):
    ws = wb.create_sheet('Jobs')
    header(ws, ['Fit', 'Source', 'Title', 'Company', 'Location', 'Posted', 'Level', 'Flags', 'Skills you have',
                'Send resume', 'Job link', 'Posted by', 'Poster profile', 'Contact 1', 'Status 1', 'Contact 2',
                'Status 2', 'Contacts there'],
           [7, 9, 38, 26, 24, 11, 14, 28, 34, 14, 40, 22, 30, 24, 13, 24, 13, 9])
    contacts = contacts_by_company(data)
    rows = job_rows(data)
    for row, job in enumerate(rows, 2):
        there = contacts.get(company_key(job['company']), [])
        values = [job['fit'], job['source'], job['title'], job['company'], job['location'], job['posted'],
                  job['level'], job['flags'], job['skills'], job['resume'], job['url'], job['poster'], job['poster_url']]
        for column, value in enumerate(values, 1):
            put(ws, row, column, value)
        link(ws.cell(row, 11), job['url'])
        link(ws.cell(row, 13), job['poster_url'])
        for column, person in zip((14, 16), there[:2]):
            person_link(ws, row, column, person)
            live(ws, row, column + 1, person, 'Status')
        ws.cell(row, 18, len(there) or None)
    if not rows:
        put(ws, 2, 1, 'No jobs yet. They come from Saved Jobs.csv in your export, or from data/jobs.json.')
    ws.auto_filter.ref = f'A1:R{max(len(rows) + 1, 2)}'
    return rows


def job_row(job, source, posted):
    """One posting. A closed one says so, whatever its fit score was."""
    from ..people.score import resume_track
    skills = (job.get('skills') or []) + (job.get('other_skills') or [])
    closed = job.get('open') is False or job.get('is_open') is False
    unchecked = 'Saved' if source == 'saved' and job.get('open') is None else 'Check'
    return {
        'fit': 'Closed' if closed else job.get('fit') or unchecked, 'source': source, 'title': job.get('title'),
        'company': job.get('company'), 'location': job.get('location'), 'posted': posted,
        'level': job.get('seniority_level'), 'flags': ', '.join(job.get('flags') or []), 'skills': ', '.join(skills),
        'resume': resume_track(job.get('title'), ' '.join(job.get('skills') or [])), 'url': job.get('url'),
        'poster': job.get('poster_name'), 'poster_url': job.get('poster_url'),
    }


def job_rows(data):
    """Postings the search found, then your saved jobs, best fit first."""
    contacts = contacts_by_company(data)
    out = [job_row(j, 'search', j.get('posted_date')) for j in data['jobs']]
    known = {j['url'] for j in out}
    out += [job_row(j, 'saved', j.get('saved_on')) for j in data['saved_jobs'] if j.get('url') not in known]
    ranks = ('Good', 'Check', 'Saved', 'Closed', 'Skip')
    out.sort(key=lambda j: str(j.get('posted')), reverse=True)
    out.sort(key=lambda j: (ranks.index(j['fit']) if j['fit'] in ranks else 2,
                            -len(contacts.get(company_key(j['company']), []))))
    return out


def applications(wb, data):
    ws = wb.create_sheet('Applications')
    header(ws, ['Applied on', 'Company', 'Job title', 'Resume used', 'Job link', 'Contacts there', 'Best contact',
                'Their status', 'Their outcome', 'Follow-up message'], [11, 28, 40, 34, 40, 9, 26, 13, 15, 18])
    contacts = contacts_by_company(data)
    for row, a in enumerate(data['applications'], 2):
        there = contacts.get(company_key(a['company']), [])
        put(ws, row, 1, a['date']).number_format = 'yyyy-mm-dd'
        put(ws, row, 2, a['company'])
        put(ws, row, 3, a['title'])
        put(ws, row, 4, a['resume'])
        link(put(ws, row, 5, a['url']), a['url'])
        ws.cell(row, 6, len(there) or None)
        if there:
            person_link(ws, row, 7, there[0])
            live(ws, row, 8, there[0], 'Status')
            live(ws, row, 9, there[0], 'Outcome')
            live(ws, row, 10, there[0], 'Message type')
    ws.auto_filter.ref = f'A1:J{max(len(data["applications"]) + 1, 2)}'


def companies(wb, data, last):
    ws = wb.create_sheet('Companies')
    header(ws, ['Company', 'Contacts', 'Recruiters', 'Hiring managers', 'Developers', 'Messaged', 'Replies',
                'Named in a reply', 'Jobs found', 'You applied', 'Contact 1', 'Status 1', 'Contact 2', 'Status 2'],
           [36, 10, 11, 16, 12, 10, 9, 16, 10, 11, 24, 13, 24, 13])
    contacts = contacts_by_company(data)
    postings, applied = defaultdict(int), defaultdict(int)
    for job in data['jobs']:
        postings[company_key(job.get('company'))] += 1
    for a in data['applications']:
        applied[company_key(a['company'])] += 1
    names = defaultdict(set)
    for key, people in contacts.items():
        names[key] = {p['company'] for p in people}
    company, status, outcome = area('Company', last), area('Status', last), area('Outcome', last)
    ordered = sorted(contacts, key=lambda k: (-postings[k], -applied[k], -len(contacts[k]), k))
    for row, key in enumerate(ordered, 2):
        people = contacts[key]
        label = min(names[key], key=len)
        put(ws, row, 1, label)
        ws.cell(row, 2, len(people))
        for column, segment in ((3, 'Recruiter'), (4, 'Hiring manager'), (5, 'Developer')):
            ws.cell(row, column, sum(p['segment'] == segment for p in people))
        not_sent = '+'.join(f'COUNTIFS({company},$A{row},{status},"{s}")' for s in config.NOT_SENT)
        ws.cell(row, 6, f'=COUNTIF({company},$A{row})-({not_sent})')
        ws.cell(row, 7, f'=COUNTIFS({company},$A{row},{outcome},"?*")')
        put(ws, row, 8, 'yes' if any(name in label.lower() for name in config.REFERRED) else '')
        ws.cell(row, 9, postings[key] or None)
        ws.cell(row, 10, applied[key] or None)
        for column, person in zip((11, 13), people[:2]):
            person_link(ws, row, column, person)
            live(ws, row, column + 1, person, 'Status')
    ws.auto_filter.ref = f'A1:N{max(len(ordered) + 1, 2)}'


def playbook(wb, path):
    with open(path, 'rb') as f:
        book = tomllib.load(f)
    ws = wb.create_sheet('Playbook')
    ws['A1'] = 'How to talk to each person (the messages themselves are on the Templates sheet)'
    ws['A1'].font = TITLE
    header(ws, ['Who', 'They care about', 'Lead with', 'Your ask', 'Avoid', 'Message used'], [28, 44, 52, 44, 48, 18],
           row=2)
    row = 2
    for row, r in enumerate(book['role'], 3):
        used = ROLES.get(r['name'], ('', ''))[1]
        for column, value in enumerate((r['name'], r['cares'], r['lead'], r['ask'], r['avoid'], used), 1):
            put(ws, row, column, value).alignment = WRAP
    row += 2
    ws.cell(row, 1, 'When they reply').font = TITLE
    row += 1
    for column, title in enumerate(('They say', 'You answer (EN)', 'You answer (FR)'), 1):
        ws.cell(row, column, title).font = BOLD
    for reply in book['reply']:
        row += 1
        for column, key in enumerate(('when', 'EN', 'FR'), 1):
            put(ws, row, column, reply[key]).alignment = WRAP
        ws.row_dimensions[row].height = 60
