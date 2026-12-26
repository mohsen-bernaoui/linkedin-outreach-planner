"""Where each person stands: from messages, your edits, and what is due next."""
import datetime as dt

from .. import config

RANK = {'To contact': 0, 'Earlier contact': 1, 'In touch': 1, 'Sent': 2, 'Followed up': 3, 'Last note sent': 4,
        'Replied': 5, 'Checked in': 6, 'Applied': 6, 'Meeting': 7, 'Closed': 8, 'Skip': 9}


def from_conversations(convs, labels):
    """(status, last message date, outcome) for one person's conversations."""
    mine = [c for c in convs if c.mine]
    if not mine:
        return 'To contact', None, ''
    last = max(c.last_sent for c in mine)
    started = [c for c in mine if c.started_by_me and c.started >= config.CAMPAIGN_START]
    if not started:
        recent = any(c.last_sent >= config.CAMPAIGN_START for c in mine)
        return ('In touch' if recent else 'Earlier contact'), last, ''
    for c in started:
        if c.replied:
            return 'Replied', last, labels.get(c.id, 'Read it')
    sent = max(len(c.mine) for c in started)
    return ('Sent', 'Followed up', 'Last note sent')[min(sent, 3) - 1], last, ''


def as_day(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def merge(auto, previous):
    """Keep your edits; let newer facts from the export move a person forward."""
    status, date, outcome = auto
    if not previous:
        return status, date, outcome
    user = previous.get('Status') or status
    if status != (previous.get('Auto status') or status):
        user = max(user, status, key=lambda s: RANK.get(s, 0))
    date = max([d for d in (date, as_day(previous.get('Last message'))) if d], default=None)
    return user, date, previous.get('Outcome') or outcome


def next_action(status, date, outcome, remind=None, first_sent=None):
    """(action, due date) or ('', None). The All Connections sheet has the same rule as a formula."""
    if remind and status not in ('Closed', 'Skip') and (not date or date < remind):
        return 'Reminder', remind
    if not date:
        return '', None
    if status == 'Replied' and outcome == 'Door open':
        return 'Open door check-in', max(config.ROUTINE_START, date + dt.timedelta(days=14))
    if status == 'Sent':
        return 'Follow-up 1', date + dt.timedelta(days=config.FOLLOWUP_1_DAYS)
    # people first written to before the routine started get one second message only
    if status == 'Followed up' and (not first_sent or first_sent >= config.ROUTINE_START):
        return 'Last note', date + dt.timedelta(days=config.FOLLOWUP_2_DAYS)
    return '', None
