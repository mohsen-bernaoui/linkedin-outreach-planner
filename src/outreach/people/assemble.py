"""Build one record per person from the exports, the old tracker, pasted pages, enrichment and your edits."""
import csv
import datetime as dt
from collections import defaultdict

import pandas as pd

from .. import config
from ..analysis.conversations import conversations, reply_labels
from ..enrich import store
from ..ingest import complete_export, connections_page, export, tracker
from ..ingest.export import url_key
from .classify import apply_previous, group_all, language
from .clean import clean
from ..jobs.flags import wanted_title
from .score import ROLES, company_key, queue_order, resume_track, role, tier
from .status import as_day, from_conversations, merge

MONTHS_FR = ('janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
             'novembre', 'décembre')


def connections_table(folder, manual):
    """Classified connections. Blank company/position are filled, most trusted source first:
    the export, your old tracker, older exports, your pasted page, then scraped details."""
    raw = export.connections(folder)
    for col in ('Company', 'Position', 'Email Address'):
        if col not in raw:
            raw[col] = ''
    old = tracker.old_tracker(config.OLD_TRACKER)
    older = export.older_details(folder)
    found = store.load(config.ENRICHMENT)
    pasted = connections_page.match(
        connections_page.load(config.INBOX, config.UPLOADS),
        [(r['URL'], f"{r['First Name']} {r['Last Name']}", _day(r['Connected On']))
         for r in raw.to_dict('records') if r['URL']])
    known = {connections_page.name_key(c): c
             for c in [str(r.get('Company') or '') for r in [*old.values(), *older.values()]] if c}
    sources = {}
    for i, url in raw['URL'].items():
        key = url_key(url)
        if not key:
            continue
        headline = pasted.get(key, ('', None))[0]
        options = [
            ('export', {col: raw.at[i, col] for col in ('Company', 'Position', 'Email Address')}),
            ('old tracker', {'Company': old.get(key, {}).get('Company'), 'Position': old.get(key, {}).get('Position'),
                             'Email Address': old.get(key, {}).get('Email')}),
            (older.get(key, {}).get('source', 'older export'), older.get(key, {})),
            ('pasted page', {'Company': connections_page.company_from(headline, known), 'Position': headline}),
            (f"{found.get(key, {}).get('source', 'scraped')} {found.get(key, {}).get('fetched_on', '')}".strip(),
             {'Company': found.get(key, {}).get('company'), 'Position': found.get(key, {}).get('position'),
              'Email Address': found.get(key, {}).get('email')}),
        ]
        for column in ('Company', 'Position', 'Email Address'):
            for label, values in options:
                if values.get(column):
                    raw.at[i, column] = str(values[column])
                    if column == 'Position':
                        sources[key] = label
                    break
    df, stats = clean(raw)
    df = group_all(df)
    for workbook in manual:   # Group and Priority you changed by hand in those files win
        if workbook.exists():
            df, _, _ = apply_previous(df, workbook)
    stats['new'] = sum(1 for u in df['URL'] if u and url_key(u) not in old)
    stats['old_keys'] = set(old)
    stats['title_sources'] = sources
    stats['headlines'] = {key: headline for key, (headline, _) in pasted.items()}
    return df, stats, found


def _day(text):
    try:
        return dt.datetime.strptime(text, '%d %b %Y').date()
    except ValueError:
        return None


def job_index(jobs):
    out = defaultdict(list)
    for job in jobs:
        # only a job that fits and names two of your skills can shape a message
        if job.get('fit') != 'Skip' and job.get('is_open') is not False and len(job.get('skills') or []) >= 2:
            out[company_key(job.get('company'))].append(job)
    out.pop('', None)
    return out


def checked_jobs(saved, checked):
    """Your saved jobs, with what the last re-check found on top."""
    known = {j['url']: j for j in checked}
    return [{**j, **known.get(j['url'], {})} for j in saved]


def load_followups(path):
    """url -> {'remind_on': date, 'draft': text} that you (or the first build) wrote for single people."""
    if not path.exists():
        return {}
    with open(path, encoding='utf-8-sig', newline='') as f:
        return {url_key(r['url']): {'remind_on': as_day(r.get('remind_on')), 'draft': r.get('draft') or ''}
                for r in csv.DictReader(f)}


def person_record(key, r, data, extra):
    company, position = str(r['Company']).strip(), str(r['Position']).strip()
    old_row = data['previous']['people'].get(key) or {}
    convs = data['by_person'].get(key, [])
    auto = from_conversations(convs, data['labels'])
    status, last, outcome = merge(auto, old_row or None)
    name_role = role(r.get('Group', ''), company, position)
    lang = r.get('Language') if r.get('Language') in ('EN', 'FR') else 'EN'
    if 'French' in (extra.get('languages') or []) or language(position, company) == 'FR':
        lang = 'FR'
    connected = r.get('Connected On')
    preset = data['followups'].get(key, {})
    started = [c.started for c in convs if c.started_by_me and c.started >= config.CAMPAIGN_START]
    return {
        'url': r['URL'], 'key': key, 'name': r['Full Name'],
        'first': str(r.get('First Name (clean)') or r['Full Name'].split(' ')[0]),
        'company': company, 'position': position, 'group': r.get('Group', ''),
        'group_priority': r.get('Priority') or 'C', 'why': r.get('Why reach out', ''), 'email': r.get('Email', ''),
        'seniority': r.get('Seniority', ''), 'confidence': r.get('Confidence', ''),
        'matched': r.get('Matched on', ''), 'also': r.get('Also fits', ''),
        'auto_group': r.get('Auto Group', ''), 'auto_priority': r.get('Auto Priority', ''),
        'connected': connected.date() if isinstance(connected, pd.Timestamp) and not pd.isna(connected) else None,
        'lang': old_row.get('Language') or lang, 'status': status, 'outcome': outcome, 'last': last,
        'auto_status': auto[0], 'first_sent': min(started) if started else None,
        'notes': old_row.get('Notes', ''), 'resume_sent': old_row.get('Resume sent', ''),
        'remind': as_day(old_row['Remind on']) if 'Remind on' in old_row else preset.get('remind_on'),
        'draft': old_row['Draft reply'] if 'Draft reply' in old_row else preset.get('draft', ''),
        'role': name_role, 'segment': ROLES[name_role][0], 'base_type': ROLES[name_role][1],
        'job': '', 'job_url': '', 'month': '', 'year': '', 'why_first': '',
        'skill1': old_row.get('Skill 1', ''), 'skill2': old_row.get('Skill 2', ''),
        'project': old_row.get('Project', ''),
        'headline': data['stats']['headlines'].get(key, ''),
        'title_source': data['stats']['title_sources'].get(key, ''),
        'location': extra.get('location', ''),
        'new': bool(r['URL']) and key not in data['stats']['old_keys'],
        'near': False, 'first_list': False, 'order': 0, 'skipped_until': None,
    }


def best_contact(people):
    """The person to write to first at one company."""
    order = list(ROLES)
    waiting = [p for p in people if p['status'] == 'To contact' and p['segment']]
    return min(waiting, key=lambda p: (order.index(p['role']), p['group_priority'], p['name']), default=None)


def assign_reasons(people, data):
    """Choose the message and mark who comes first: endorsers, applications, open and closed jobs."""
    by_company = defaultdict(list)
    for p in people:
        if company_key(p['company']):
            by_company[company_key(p['company'])].append(p)

    open_jobs = job_index(data['jobs'] + [j for j in data['saved_jobs'] if j.get('open')])
    applied = defaultdict(list)
    for a in data['applications']:
        applied[company_key(a['company'])].append(a)
    closed = defaultdict(list)
    for job in data['saved_jobs']:
        if job.get('open') is False and wanted_title(job.get('title')):   # never quote an unrelated role
            closed[company_key(job['company'])].append(job)

    for company, group in by_company.items():
        jobs, sent, shut = open_jobs.get(company), applied.get(company), closed.get(company)
        for p in group:
            p['near'] = bool(jobs or sent)
            if jobs:
                job = jobs[0]
                p['job'], p['job_url'] = job.get('title', ''), job.get('url', '')
                skills = [*(job.get('skills') or []), '', '']
                p['skill1'], p['skill2'] = p['skill1'] or skills[0], p['skill2'] or skills[1]
                p['project'] = p['project'] or 'a recent project'
                if p['segment'] in ('Recruiter', 'Hiring manager'):
                    p['base_type'] = 'Open job'
        best = best_contact(group)
        if not best:
            continue
        if jobs:
            best['first_list'], best['why_first'] = True, 'Open job at their company'
        if sent:
            latest = sent[0]
            recent = bool(latest['date']) and latest['date'] >= config.APPLIED_RECENT
            best['base_type'] = 'Applied recently' if recent else 'Applied long ago'
            best['job'], best['job_url'] = latest['title'], latest['url']
            if latest['date']:
                best['month'] = (MONTHS_FR[latest['date'].month - 1] if best['lang'] == 'FR'
                                 else latest['date'].strftime('%B'))
                best['year'] = str(latest['date'].year)
            if recent:
                best['first_list'], best['why_first'] = True, f"You applied: {latest['title']}"
            else:
                best['why_first'] = f"You applied in {best['year']}"
        elif shut and not jobs:
            best['base_type'], best['why_first'] = 'Closed job', 'A job you saved there has closed'
            best['job'], best['job_url'] = shut[0]['title'], shut[0]['url']

    for p in people:
        if p['key'] in data['endorsers'] and p['segment'] and p['status'] == 'To contact':
            p['base_type'], p['first_list'] = 'Endorsed', True
            p['why_first'] = f"Endorsed you {data['endorsers'][p['key']]} times"
        p['tier'] = tier(p['role'], p['group_priority'], p['position'], p['company'], p['near'])
        p['resume'] = resume_track(p['job'], p['position'])


def rank(data):
    """Choose each person's message and order the queue. Run again after your edits are applied."""
    people = data['people']
    assign_reasons(people, data)
    messaged = {company_key(p['company']) for p in people if p['status'] not in config.NOT_SENT} - {''}
    queue_order(people, messaged, config.REFERRED)


def collect(jobs, saved=()):
    """Everything the files say, without anything you typed in the app."""
    folder = export.latest_export(config.EXPORTS, config.INBOX, config.UPLOADS)
    df, stats, found = connections_table(folder, (config.OLD_TRACKER,))
    convs = conversations(export.messages(folder))
    by_person = defaultdict(list)
    for c in convs:
        by_person[url_key(c.other_url)].append(c)
    data = {
        'connections': df, 'stats': stats, 'conversations': convs, 'by_person': by_person,
        'labels': reply_labels(config.REPLY_LABELS), 'jobs': jobs, 'folder': folder,
        'previous': {'people': {}},
        'export_date': export.export_date(folder), 'invitations': export.invitations(folder),
        'applications': complete_export.applications(folder),
        'saved_jobs': checked_jobs(complete_export.saved_jobs(folder), saved),
        'endorsers': complete_export.endorsers(folder),
        'followups': load_followups(config.FOLLOWUPS), 'today': dt.date.today(),
    }

    rows = {url_key(r['URL']): r for r in df.to_dict('records') if r['URL']}
    for key, group in by_person.items():  # people you wrote to who are not (or no longer) connections
        if key not in rows and any(c.mine for c in group):
            rows[key] = {'URL': group[0].other_url, 'Full Name': group[0].other_name, 'Company': '', 'Position': '',
                         'Group': '', 'Priority': 'C', 'Language': 'EN', 'Connected On': None,
                         'First Name (clean)': group[0].other_name.split(' ')[0]}

    # group, priority, newest first: the order of the old workbook
    data['people'] = [person_record(key, r, data, found.get(key, {})) for key, r in rows.items()]
    return data
