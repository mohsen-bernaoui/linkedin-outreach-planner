"""Whose profile is worth looking up, most useful first."""
from ..ingest.export import url_key
from ..people.score import company_key


def candidates(data, fetched, provider='tavily'):
    """[(url, name, reason)]. People with no title or company come first; nobody is asked twice of one provider."""
    people = [p for p in data['people'] if p['group']]
    newest = sorted(people, key=lambda p: p['connected'].toordinal() if p['connected'] else 0, reverse=True)
    open_companies = {company_key(j.get('company')) for j in data['jobs'] if j.get('fit') != 'Skip'} - {''}
    waiting = [p for p in people if p['status'] == 'To contact']
    groups = [
        ('new connection, no title', [p for p in newest if p['new'] and not p['position']]),
        ('no title', [p for p in newest if not p['position']]),
        ('no company', sorted((p for p in newest if not p['company']),
                              key=lambda p: (not p['segment'], p['group_priority']))),
        ('company has an open job',
         [p for p in waiting if p['segment'] and company_key(p['company']) in open_companies]),
        ('recruiter, unclear if tech', sorted((p for p in waiting if p['segment'] == 'Recruiter' and p['tier'] == 'Cold'),
                                              key=lambda p: p['order'])),
        ('tech leader', sorted((p for p in waiting if p['segment'] == 'Hiring manager'), key=lambda p: p['order'])),
    ]
    out, seen = [], set()
    for reason, group in groups:
        for p in group:
            key = url_key(p['url'])
            if key and key not in seen and provider not in fetched.get(key, {}).get('tried', {}):
                seen.add(key)
                out.append((p['url'], p['name'], reason))
    return out
