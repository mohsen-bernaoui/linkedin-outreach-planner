"""Follow-ups due and replies to answer."""
import datetime as dt
import tomllib

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from ... import config
from ...db.models import Conversation
from ...db.session import session
from ...reminders.calendar_csv import due_list
from ...service import state, today
from ..schemas import Message

router = APIRouter(tags=['replies'])


class Due(Message):
    due: dt.date


class Reply(BaseModel):
    key: str
    name: str
    company: str
    position: str
    url: str
    language: str
    started: dt.date
    reply_text: str
    waiting: bool
    outcome: str
    status: str
    draft: str


class Answer(BaseModel):
    when: str
    EN: str
    FR: str


class Replies(BaseModel):
    items: list[Reply]
    answers: list[Answer]
    outcomes: list[str]


@router.get('/followups')
def followups(days: int = 7) -> list[Due]:
    current, now = state.current(), dt.date.today()
    out = []
    for due, action, p in due_list(current.people, now + dt.timedelta(days=min(days, 60))):
        out.append(Due(**today.item(p, action, current.templates, now), due=due))
    return out


@router.get('/replies')
def replies() -> Replies:
    current = state.current()
    with open(config.PLAYBOOK, 'rb') as f:
        answers = tomllib.load(f)['reply']
    with session() as s:
        waiting = {c.id for c in today.waiting_replies(s, current)}
        found = s.scalars(select(Conversation).where(Conversation.replied,
                                                     Conversation.started >= config.CAMPAIGN_START)
                          .order_by(Conversation.started.desc())).all()
    items = []
    for c in found:
        p = current.by_key.get(c.person_key)
        if p:
            items.append(Reply(key=p['key'], name=p['name'], company=p['company'], position=p['position'],
                               url=p['url'], language=p['lang'], started=c.started, reply_text=c.reply_text,
                               waiting=c.id in waiting, outcome=p['outcome'], status=p['status'],
                               draft=str(p['draft'])))
    items.sort(key=lambda r: not r.waiting)
    return Replies(items=items, answers=answers, outcomes=list(config.OUTCOMES))
