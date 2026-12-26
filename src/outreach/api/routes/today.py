import datetime as dt

from fastapi import APIRouter
from pydantic import BaseModel

from ...db.session import session
from ...service import actions, state, today
from ..schemas import Change, Local, Message, change

router = APIRouter(tags=['today'])


class Today(BaseModel):
    date: dt.date
    routine_start: dt.date
    weekend: bool
    limit: int
    sent_today: int
    last_sent_at: Local | None
    paused_until: str | None
    replies_waiting: int
    followups_due: int
    reminders_due: int
    todos_open: int
    queue: list[Message]


@router.get('/today')
def view() -> Today:
    current = state.current()
    with session() as s:
        return Today(**today.view(s, current))


@router.post('/today/pause')
def pause() -> Change:
    """LinkedIn showed a warning: stop until tomorrow."""
    until = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    with session() as s:
        return change(actions.change(s, 'setting', 'paused_until', {'value': until}, 'paused', 'Paused until tomorrow'))


@router.post('/today/resume')
def resume() -> Change:
    with session() as s:
        return change(actions.change(s, 'setting', 'paused_until', {'value': ''}, 'resumed', 'Started again'))
