"""The next weeks of messages, one row each. Same order rules as the Today sheet, assuming no replies."""
import datetime as dt

from .. import config
from ..messages.render import render
from ..people.status import next_action

FOLLOW_UP_TO = {'To contact': 'Sent', 'Sent': 'Followed up', 'Followed up': 'Last note sent',
                'Replied': 'Checked in'}


def resume_file(person):
    if not person['base_type']:
        return ''
    return f"{config.RESUME_PREFIX}_{person['resume']}_{'FR' if person['lang'] == 'FR' else 'EN'}.pdf"


def message_row(person, kind, day, slot, templates):
    if person.get('draft') and person['status'] == 'Replied':
        text = person['draft']
    else:
        fields = {k: person.get(k, '') for k in ('company', 'job', 'skill1', 'skill2', 'project', 'month', 'year')}
        text = render(templates, kind, person['lang'], name=person['first'], **fields)
    per_sitting = max(config.DAILY_LIMIT // len(config.SITTINGS), 1)
    return {
        'Date': day.isoformat(), 'Time': config.SITTINGS[min(slot // per_sitting, len(config.SITTINGS) - 1)],
        'Name': person['name'], 'Company': person['company'], 'Position': person['position'],
        'Group': person['group'], 'Priority': person['group_priority'], 'Role': person['role'], 'Type': kind,
        'Language': person['lang'], 'Message': text, 'Resume file': resume_file(person), 'Profile': person['url'],
        'Why first': person['why_first'],
    }


def _pools(state):
    """People not written to yet: those with a reason to go first, then one pool per segment."""
    fresh = [p for p in state.values()
             if p['segment'] and p['status'] == 'To contact' and not next_action(
                 p['status'], p['last'], p['outcome'], p['remind'], p['first_sent'])[0]]
    first = sorted((p for p in fresh if p['first_list']),
                   key=lambda p: (p['group_priority'], config.SEGMENTS.index(p['segment']), p['order']))
    pools = {s: sorted((p for p in fresh if p['segment'] == s and not p['first_list']),
                       key=lambda p: (p['group_priority'], p['order'])) for s in config.SEGMENTS}
    return first, pools


def _batch(state, day, first, pools, mixed, limit):
    """One day: due follow-ups, then people with a reason, then the mix. Returns (batch, mixed)."""
    due = []
    for p in state.values():
        action, on = next_action(p['status'], p['last'], p['outcome'], p['remind'], p['first_sent'])
        if action and on <= day:
            due.append((on, 'Follow-up 1' if action == 'Reminder' else action, p['name'], p))
    due.sort(key=lambda x: (x[1] != 'Open door check-in', x[0], x[2]))
    cap = config.DAILY_LIMIT if day <= config.FIRST_WEEK_END else config.FOLLOWUP_SLOTS_LATER
    batch = [(p, kind) for _, kind, _, p in due[:min(cap, limit)]]
    while len(batch) < limit and first:
        p = first.pop(0)
        batch.append((p, p['base_type']))
    while len(batch) < limit and any(pools.values()):
        segment = config.MIX[mixed % len(config.MIX)]
        mixed += 1
        pool = pools[segment] or next(q for q in pools.values() if q)
        p = pool.pop(0)
        batch.append((p, p['base_type']))
    return batch, mixed


def queue_for(people, day, limit):
    """[(person, message kind)] still to send on one day."""
    state = {p['url']: p for p in people}
    first, pools = _pools(state)
    return _batch(state, day, first, pools, 0, limit)[0]


def schedule(people, today, templates, days=config.PLAN_DAYS):
    state = {p['url']: dict(p) for p in people}
    first, pools = _pools(state)
    rows, day, mixed, planned = [], max(today, config.ROUTINE_START), 0, 0
    while planned < days:
        if day.weekday() >= 5:
            day += dt.timedelta(days=1)
            continue
        batch, mixed = _batch(state, day, first, pools, mixed, config.DAILY_LIMIT)
        for slot, (p, kind) in enumerate(batch):
            rows.append(message_row(p, kind, day, slot, templates))
            opened = p['status'] == 'To contact'
            p['status'] = FOLLOW_UP_TO.get(p['status'], p['status'])
            if opened:
                p['first_sent'] = day
            p['last'], p['remind'] = day, None
        planned += 1
        day += dt.timedelta(days=1)
    return rows
