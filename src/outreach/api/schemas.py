"""Shapes shared by several pages. The frontend types are generated from these."""
import datetime as dt
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel

from .. import config
from ..people.rules import ORDER

Status = Literal[config.STATUSES]
Outcome = Literal[('', *config.OUTCOMES)]
Group = Literal[tuple(ORDER)]

# Times are stored without a zone. Name it when sending them, so a PC set to another zone shows them right.
Local = Annotated[dt.datetime, AfterValidator(lambda v: v if v.tzinfo else v.astimezone())]     # the app's own
Utc = Annotated[dt.datetime, AfterValidator(lambda v: v if v.tzinfo else v.replace(tzinfo=dt.UTC))]  # LinkedIn's


class Person(BaseModel):
    key: str
    name: str
    url: str
    company: str
    position: str
    group: str
    priority: str
    role: str
    segment: str
    status: str
    outcome: str
    language: str
    email: str
    connected: dt.date | None
    last: dt.date | None
    remind: dt.date | None
    resume: str


def person(p):
    return Person(key=p['key'], name=p['name'], url=p['url'], company=p['company'], position=p['position'],
                  group=p['group'], priority=p['group_priority'], role=p['role'], segment=p['segment'],
                  status=p['status'], outcome=p['outcome'], language=p['lang'], email=p['email'],
                  connected=p['connected'], last=p['last'], remind=p['remind'], resume=p['resume'])


class Message(BaseModel):
    """One message ready to copy."""
    key: str
    name: str
    company: str
    position: str
    url: str
    priority: str
    role: str
    kind: str
    action: str
    language: str
    message: str
    resume_file: str
    why: str


class Change(BaseModel):
    """Something you did, with the id that undoes it."""
    id: int
    label: str


def change(activity):
    return Change(id=activity.id, label=activity.label)


class Task(BaseModel):
    name: str
    state: str
    started: Local
    log: list[str]
