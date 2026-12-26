import datetime as dt
from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import config
from ...db.models import Activity, Conversation, Message as Sent
from ...db.session import session
from ...exports.plan import message_row, resume_file
from ...people.rules import ORDER
from ...people.score import company_key
from ...people.status import next_action
from ...service import actions, state
from ..schemas import Change, Group, Local, Outcome, Person, Status, Utc, change, person

router = APIRouter(tags=['people'])


class PeoplePage(BaseModel):
    total: int
    items: list[Person]


class Count(BaseModel):
    value: str
    count: int


class Facets(BaseModel):
    groups: list[Count]
    roles: list[Count]
    statuses: list[str]
    outcomes: list[str]
    views: list[Count]


class Line(BaseModel):
    sent_at: Utc
    mine: bool
    sender: str
    content: str


class Thread(BaseModel):
    id: str
    lines: list[Line]


class History(BaseModel):
    id: int
    at: Local
    label: str
    undone: bool


class Preview(BaseModel):
    kind: str
    message: str
    resume_file: str
    next_action: str
    due: dt.date | None


class PersonDetail(BaseModel):
    person: Person
    notes: str
    draft: str
    resume_sent: str
    skill1: str
    skill2: str
    project: str
    why_first: str
    why: str
    headline: str
    location: str
    preview: Preview | None
    threads: list[Thread]
    history: list[History]
    colleagues: list[Person]


class PersonPatch(BaseModel):
    status: Status | None = None
    outcome: Outcome | None = None
    notes: str | None = Field(None, max_length=4000)
    remind: dt.date | None = None
    resume_sent: str | None = Field(None, max_length=40)
    draft: str | None = Field(None, max_length=4000)
    lang: Literal['EN', 'FR'] | None = None
    group: Group | None = None
    group_priority: Literal['A', 'B', 'C'] | None = None
    company: str | None = Field(None, max_length=200)
    position: str | None = Field(None, max_length=300)
    skill1: str | None = Field(None, max_length=80)
    skill2: str | None = Field(None, max_length=80)
    project: str | None = Field(None, max_length=200)


class Bulk(BaseModel):
    keys: list[str] = Field(max_length=500)
    changes: PersonPatch


class SentBody(BaseModel):
    kind: str = Field(max_length=40)
    message: str = Field(max_length=4000)
    attached: bool = False


class Days(BaseModel):
    days: int = Field(ge=1, le=90)


def _clean(patch):
    """Only what was sent. An empty value clears; a choice cannot be empty."""
    fields = patch.model_dump(exclude_unset=True)
    for name in ('status', 'lang', 'group', 'group_priority'):
        if name in fields and fields[name] is None:
            del fields[name]
    return {k: ('' if v is None and k != 'remind' else v) for k, v in fields.items()}


VIEWS = {
    'Priority A': lambda p: p['group_priority'] == 'A' and p['group'],
    'To review': lambda p: p['group'] and p['confidence'] != 'High',
    'Has email': lambda p: bool(p['email']),
    'New since the old file': lambda p: p['new'],
    'No title': lambda p: p['group'] and not p['position'],
    'Messaged': lambda p: p['status'] not in config.NOT_SENT,
    "Don't contact": lambda p: p['status'] == 'Skip',
}
SORTS = {'name': (lambda p: p['name'].casefold(), False),
         'connected': (lambda p: p['connected'] or dt.date.min, True),
         'last': (lambda p: p['last'] or dt.date.min, True)}


def matching(people, q='', view='', group='', priority='', status='', role='', segment='', language=''):
    words = q.casefold().split()
    test = VIEWS.get(view)
    wanted = (('group', group), ('group_priority', priority), ('status', status), ('role', role),
              ('segment', segment), ('lang', language))
    for p in people:
        if test and not test(p):
            continue
        if any(value and p[name] != value for name, value in wanted):
            continue
        if words:
            text = f"{p['name']} {p['company']} {p['position']}".casefold()
            if not all(word in text for word in words):
                continue
        yield p


@router.get('/people')
def people(q: str = '', view: str = '', group: str = '', priority: str = '', status: str = '', role: str = '',
           segment: str = '', language: str = '', sort: str = '', page: int = Query(1, ge=1),
           size: int = Query(50, ge=1, le=200)) -> PeoplePage:
    found = list(matching(state.current().people, q, view, group, priority, status, role, segment, language))
    if sort in SORTS:
        key, reverse = SORTS[sort]
        found.sort(key=key, reverse=reverse)
    start = (page - 1) * size
    return PeoplePage(total=len(found), items=[person(p) for p in found[start:start + size]])


@router.get('/people/facets')
def facets() -> Facets:
    everyone = state.current().people

    def tally(field, names):
        counts = dict.fromkeys(names, 0)
        for p in everyone:
            if p[field] in counts:
                counts[p[field]] += 1
        return [Count(value=k, count=v) for k, v in counts.items() if v]

    return Facets(groups=tally('group', ORDER), roles=tally('role', sorted({p['role'] for p in everyone})),
                  statuses=list(config.STATUSES), outcomes=list(config.OUTCOMES),
                  views=[Count(value=name, count=sum(1 for p in everyone if test(p)))
                         for name, test in VIEWS.items()])


def _preview(p, templates):
    action, due = next_action(p['status'], p['last'], p['outcome'], p['remind'], p['first_sent'])
    if p['status'] == 'To contact':
        kind = p['base_type']
    elif p['status'] == 'Replied' and p['draft']:
        kind = 'Reply'
    else:
        kind = 'Follow-up 1' if action == 'Reminder' else action
    if not kind:
        return None
    if kind == 'Reply':
        text = p['draft']
    else:
        text = message_row(p, kind, dt.date.today(), 0, templates)['Message']
    return Preview(kind=kind, message=text, resume_file=resume_file(p), next_action=action, due=due)


@router.get('/person')
def detail(key: str) -> PersonDetail:
    current = state.current()
    p = actions.person(key)
    with session() as s:
        threads = []
        for c in s.scalars(select(Conversation).where(Conversation.person_key == key).order_by(Conversation.started)):
            lines = s.scalars(select(Sent).where(Sent.conversation_id == c.id).order_by(Sent.sent_at))
            threads.append(Thread(id=c.id, lines=[Line(sent_at=m.sent_at, mine=m.mine, sender=m.sender,
                                                       content=m.content) for m in lines]))
        history = [History(id=a.id, at=a.at, label=a.label, undone=a.undone) for a in s.scalars(
            select(Activity).where(Activity.entity == 'person', Activity.entity_id == key)
            .order_by(Activity.id.desc()).limit(20))]
    company = company_key(p['company'])
    colleagues = [person(o) for o in current.people
                  if company and o['key'] != key and company_key(o['company']) == company][:8]
    return PersonDetail(person=person(p), notes=p['notes'], draft=str(p['draft']), resume_sent=p['resume_sent'],
                  skill1=p['skill1'], skill2=p['skill2'], project=p['project'], why_first=p['why_first'],
                  why=p['why'], headline=p['headline'], location=p['location'],
                  preview=_preview(p, current.templates), threads=threads, history=history, colleagues=colleagues)


@router.patch('/person')
def edit(key: str, patch: PersonPatch) -> Change:
    with session() as s:
        return change(actions.edit_person(s, key, _clean(patch)))


@router.post('/people/bulk')
def bulk(body: Bulk) -> list[Change]:
    fields = _clean(body.changes)
    with session() as s:
        return [change(actions.edit_person(s, key, fields)) for key in body.keys]


@router.post('/person/sent')
def sent(key: str, body: SentBody) -> Change:
    with session() as s:
        return change(actions.mark_sent(s, key, body.kind, body.message, body.attached))


@router.post('/person/skip')
def skip(key: str) -> Change:
    with session() as s:
        return change(actions.skip_today(s, key))


@router.post('/person/dont-contact')
def dont_contact(key: str) -> Change:
    with session() as s:
        return change(actions.dont_contact(s, key))


@router.post('/person/postpone')
def postpone(key: str, body: Days) -> Change:
    with session() as s:
        return change(actions.postpone(s, key, body.days))


@router.post('/activities/{activity_id}/undo')
def undo(activity_id: int) -> Change:
    with session() as s:
        return change(actions.undo(s, activity_id))
