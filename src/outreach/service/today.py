"""What to do today."""
import datetime as dt

from sqlalchemy import func, select

from .. import config
from ..db import store
from ..db.models import Activity, Conversation, Reminder
from ..exports.plan import message_row, queue_for, resume_file
from ..reminders.calendar_csv import due_list


def sent_today(s, today):
    """(how many you marked sent today, when the last one was)."""
    count, last = s.execute(select(func.count(), func.max(Activity.at)).where(
        Activity.kind == 'sent', ~Activity.undone, func.date(Activity.at) == today)).one()
    return count, last


def paused_until(s, today):
    value = store.setting(s, 'paused_until')
    return value if value and dt.date.fromisoformat(value) > today else None


def item(person, kind, templates, today):
    """One message ready to send."""
    row = message_row(person, kind, today, 0, templates)
    action = 'first message' if person['status'] == 'To contact' else kind
    return {
        'key': person['key'], 'name': person['name'], 'company': person['company'], 'position': person['position'],
        'url': person['url'], 'priority': person['group_priority'], 'role': person['role'], 'kind': kind,
        'action': action, 'language': person['lang'], 'message': row['Message'],
        'resume_file': resume_file(person), 'why': person['why_first'],
    }


def waiting_replies(s, state):
    """Conversations where they answered and it is your turn."""
    rows = s.scalars(select(Conversation).where(Conversation.replied, Conversation.waiting_on_me,
                                                Conversation.started >= config.CAMPAIGN_START))
    closed = ('Closed', 'Skip', 'Checked in', 'Meeting', 'Applied')
    return [c for c in rows if (p := state.by_key.get(c.person_key)) and p['status'] not in closed]


def view(s, state, queue_size=config.DAILY_LIMIT):
    today = dt.date.today()
    count, last = sent_today(s, today)
    pause = paused_until(s, today)
    remaining = max(config.DAILY_LIMIT - count, 0)
    available = [p for p in state.people if not (p['skipped_until'] and p['skipped_until'] > today)]
    queue = [] if pause or not remaining else queue_for(available, today, min(remaining, queue_size))
    reminders = s.scalars(select(Reminder).where(~Reminder.done, Reminder.due <= today)).all()
    todos = s.scalar(select(func.count()).select_from(Reminder).where(~Reminder.done, Reminder.due.is_(None)))
    return {
        'date': today, 'routine_start': config.ROUTINE_START, 'weekend': today.weekday() >= 5,
        'limit': config.DAILY_LIMIT, 'sent_today': count, 'last_sent_at': last, 'paused_until': pause,
        'replies_waiting': len(waiting_replies(s, state)), 'followups_due': len(due_list(state.people, today)),
        'reminders_due': len(reminders), 'todos_open': todos,
        'queue': [item(p, kind, state.templates, today) for p, kind in queue],
    }
