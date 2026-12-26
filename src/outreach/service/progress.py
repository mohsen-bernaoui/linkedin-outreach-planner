"""The charts and the weekly review. Each chart is rows of {label, series...}, drawn by one component."""
import datetime as dt
from collections import Counter

from sqlalchemy import select

from .. import config
from ..analysis import summary
from ..db import store
from ..db.models import Activity, Conversation, Message
from ..ingest.export import url_key
from ..jobs.flags import OTHER_SKILLS, PLATFORM_SKILLS, found
from ..people.rules import ORDER
from ..resume.content import skill_texts
from ..workbook.charts import CITY_COUNTRY, MORE_SKILLS, NOT_COMPANIES
from ..workbook.reference_sheets import job_rows


def months_back(today, count):
    out, month = [], today.replace(day=1)
    for _ in range(count):
        out.append(month)
        month = (month - dt.timedelta(days=1)).replace(day=1)
    return out[::-1]


def _week(day):
    return day - dt.timedelta(days=day.weekday())


def country(location):
    text = (location or '').strip()
    if not text:
        return 'Unknown'
    last = text.split(',')[-1].strip()
    return CITY_COUNTRY.get(text.lower(), CITY_COUNTRY.get(last.lower(), last))


def _chart(key, title, rows, series, kind='bar', note='', percent=False):
    return {'key': key, 'title': title, 'kind': kind, 'series': series, 'note': note, 'percent': percent,
            'rows': rows}


def _messaged(p):
    return p['status'] not in config.NOT_SENT


def _rate(label, people):
    sent = [p for p in people if _messaged(p)]
    replied = sum(1 for p in sent if p['outcome'])
    return {'label': f'{label} (n={len(sent)})', 'Reply rate': round(replied / len(sent) * 100) if sent else 0}


def charts(s, state, months=12):
    today, people = dt.date.today(), [p for p in state.people if p['group']]
    span = months_back(today, months)
    month_name = {m: f'{m:%b} ’{m:%y}' for m in span}
    out = []

    grid = Counter((p['group'], p['group_priority']) for p in people)
    out.append(_chart('groups', 'Connections by group and priority',
                      [{'label': g, **{t: grid[g, t] for t in 'ABC'}} for g in ORDER], ['A', 'B', 'C'], 'stacked'))

    new = Counter(p['connected'].replace(day=1) for p in people if p['connected'])
    out.append(_chart('connections', 'New connections per month',
                      [{'label': month_name[m], 'Connections': new[m]} for m in span], ['Connections']))

    sent, accepted, keys = Counter(), Counter(), {p['key'] for p in people}
    for i in store.fact(s, 'invitations', []):
        if i.get('Direction') != 'OUTGOING':
            continue
        try:
            when = dt.datetime.strptime(i['Sent At'].split(',')[0].strip(), '%m/%d/%y').date().replace(day=1)
        except (ValueError, KeyError):
            continue
        sent[when] += 1
        accepted[when] += url_key(i.get('inviteeProfileUrl')) in keys
    out.append(_chart('invitations', 'Invitations sent and accepted',
                      [{'label': month_name[m], 'Sent': sent[m], 'Accepted': accepted[m]} for m in span],
                      ['Sent', 'Accepted']))

    funnel = (('Connected', len(people)), ('Messaged', sum(map(_messaged, people))),
              ('Replied', sum(bool(p['outcome']) for p in people)),
              ('Door open', sum(p['outcome'] in config.POSITIVE for p in people)),
              ('Interview', sum(p['outcome'] == 'Interview' or p['status'] == 'Meeting' for p in people)))
    out.append(_chart('funnel', 'From connection to interview',
                      [{'label': k, 'People': v} for k, v in funnel], ['People'], 'hbar'))

    slices = [_rate(g, [p for p in people if p['group'] == g]) for g in ORDER]
    slices += [_rate(f'Segment: {x}', [p for p in people if p['segment'] == x]) for x in config.SEGMENTS]
    slices += [_rate(f'Language: {x}', [p for p in people if p['lang'] == x]) for x in ('EN', 'FR')]
    slices += [_rate(f'Resume: {x}', [p for p in people if p['resume_sent'].startswith(x)])
               for x in ('AI', 'Java', 'FullStack')]
    out.append(_chart('reply_rate', 'Reply rate', [r for r in slices if not r['label'].endswith('(n=0)')],
                      ['Reply rate'], 'hbar', 'n is how many you messaged. Small n means little.', True))

    outcomes = Counter(p['outcome'] for p in people if p['outcome'])
    out.append(_chart('outcomes', 'What they answered',
                      [{'label': o, 'People': outcomes[o]} for o in config.OUTCOMES if outcomes[o]],
                      ['People'], 'hbar'))

    first = Counter(_week(p['first_sent']) for p in state.people if p['first_sent'])
    other = Counter(_week(p['last']) for p in state.people if p['last'] and not p['first_sent'] and _messaged(p))
    start = _week(max(config.CAMPAIGN_START, span[0]))
    weeks = [start + dt.timedelta(weeks=i) for i in range((_week(today) - start).days // 7 + 1)][-12:]
    out.append(_chart('weekly', 'People messaged per week',
                      [{'label': f'{w:%d %b}', 'Sent': first[w] + other[w],
                        'Plan': config.DAILY_LIMIT * 5 if w >= config.ROUTINE_START else 0} for w in weeks],
                      ['Sent', 'Plan']))

    companies = Counter(p['company'] for p in people
                        if p['company'] and p['company'].lower() not in NOT_COMPANIES)
    top = companies.most_common(20)
    written = Counter(p['company'] for p in people if _messaged(p))
    out.append(_chart('companies', 'Top 20 companies by contacts',
                      [{'label': n, 'Contacts': c, 'Messaged': written[n]} for n, c in top],
                      ['Contacts', 'Messaged'], 'hbar'))

    rows = job_rows({'people': state.people, 'jobs': state.jobs, 'saved_jobs': state.saved_jobs})
    places = Counter((country(j['location']), j['resume']) for j in rows)
    most = [c for c, _ in Counter(country(j['location']) for j in rows).most_common(10)]
    tracks = ['AI', 'Java', 'FullStack']
    out.append(_chart('postings', 'Job postings by country and role',
                      [{'label': c, **{t: places[c, t] for t in tracks}} for c in most], tracks, 'stacked'))

    listed, shown = skill_texts(config.RESUME_CONTENT)
    patterns = {**PLATFORM_SKILLS, **OTHER_SKILLS, **MORE_SKILLS}
    described = [j for j in state.jobs if j.get('description')]
    asked = Counter(k for j in described for k in found(patterns, j['description']))
    skills = [{'label': k if found({k: patterns[k]}, shown) else f'{k} (practise)',
               'Asked in postings': round(c / max(len(described), 1) * 100)} for k, c in asked.most_common(15)]
    out.append(_chart('skills', 'Skills postings ask for', skills, ['Asked in postings'], 'hbar',
                      '"practise" means no role or project on your resume shows it yet.', True))

    applied = Counter(a['date'].replace(day=1) for a in state.applications
                      if a['date'] and a['stage'] != 'To apply')
    out.append(_chart('applications', 'Applications per month',
                      [{'label': month_name[m], 'Applications': applied[m]} for m in span], ['Applications']))

    mine = [m for m in s.scalars(select(Message.sent_at).where(Message.mine))
            if m.date() >= config.CAMPAIGN_START]
    busy = []
    for day, count in sorted(Counter(t.date() for t in mine).items()):
        if count >= 15:
            times = sorted(t for t in mine if t.date() == day)
            peak = max(sum(dt.timedelta() <= x - a < dt.timedelta(hours=1) for x in times) for a in times)
            busy.append({'label': f'{day:%d %b}', 'Messages': count, 'Most in one hour': peak})
    out.append(_chart('pacing', 'Busy days', busy, ['Messages', 'Most in one hour'], 'bar',
                      'Your account was limited twice after bursts. Spread sending out.'))
    return out


def week_review(s, state):
    """This week next to last week."""
    today = dt.date.today()
    this = _week(today)
    last = this - dt.timedelta(weeks=1)

    def count(dates, start):
        return sum(1 for d in dates if d and start <= d < start + dt.timedelta(weeks=1))

    marked = [a.date() for a in s.scalars(select(Activity.at).where(Activity.kind == 'sent', ~Activity.undone))]
    exported = [m.date() for m in s.scalars(select(Message.sent_at).where(Message.mine))]
    replies = [c.started for c in s.scalars(select(Conversation).where(Conversation.replied))]
    applied = [a['date'] for a in state.applications if a['stage'] != 'To apply']
    connected = [p['connected'] for p in state.people]
    sent = [max(count(marked, w), count(exported, w)) for w in (this, last)]
    return [
        {'label': 'Messages sent', 'now': sent[0], 'before': sent[1]},
        {'label': 'Conversations that got a reply', 'now': count(replies, this), 'before': count(replies, last)},
        {'label': 'Applications', 'now': count(applied, this), 'before': count(applied, last)},
        {'label': 'New connections', 'now': count(connected, this), 'before': count(connected, last)},
    ]
