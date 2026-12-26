"""Lay your edits over the facts of one person."""
from ..people.rules import WHY
from ..people.score import ROLES, role
from ..people.status import as_day, merge

DATE_FIELDS = ('connected', 'last', 'first_sent', 'remind', 'skipped_until')
PLAIN = ('notes', 'resume_sent', 'draft', 'lang', 'skill1', 'skill2', 'project', 'company', 'position', 'group',
         'group_priority', 'first_sent', 'remind', 'skipped_until')


def revive(record):
    """A stored record with real dates again."""
    p = dict(record)
    for name in DATE_FIELDS:
        p[name] = as_day(p.get(name))
    return p


def apply_edit(p, fields):
    if not fields:
        return p
    # A newer export that shows a reply still moves your status forward (people/status.py).
    previous = {'Status': fields.get('status'), 'Auto status': fields.get('auto_status'),
                'Last message': fields.get('last'), 'Outcome': fields.get('outcome')}
    p['status'], p['last'], p['outcome'] = merge((p['status'], p['last'], p['outcome']), previous)
    for name in PLAIN:
        if name in fields:
            p[name] = as_day(fields[name]) if name in DATE_FIELDS else fields[name]
    if {'company', 'position', 'group'} & fields.keys():
        p['role'] = role(p['group'], p['company'], p['position'])
        p['segment'], p['base_type'] = ROLES[p['role']]
        p['why'] = WHY.get(p['group'], p['why'])
    return p
