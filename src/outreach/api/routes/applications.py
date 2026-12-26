import datetime as dt
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ...db.models import Application
from ...db.session import session
from ...people.score import company_key
from ...service import actions, state
from ...workbook.reference_sheets import contacts_by_company
from ..schemas import Change, Person, change, person

router = APIRouter(tags=['applications'])

STAGES = ('To apply', 'Applied', 'Interview', 'Offer', 'Closed')
Stage = Literal[STAGES]


class Card(BaseModel):
    id: int
    company: str
    title: str
    url: str
    date: dt.date | None
    resume: str
    stage: str
    notes: str
    contact: Person | None
    contact_count: int


class NewApplication(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=200)
    url: str = Field('', max_length=600)
    stage: Stage = 'Applied'


class ApplicationPatch(BaseModel):
    stage: Stage | None = None
    notes: str | None = Field(None, max_length=4000)
    resume: str | None = Field(None, max_length=200)


@router.get('/applications')
def applications() -> list[Card]:
    current = state.current()
    contacts = contacts_by_company({'people': current.people})
    out = []
    for a in current.applications:
        there = contacts.get(company_key(a['company']), [])
        out.append(Card(**a, contact=person(there[0]) if there else None, contact_count=len(there)))
    return out


@router.post('/applications')
def add(body: NewApplication) -> Change:
    if body.url and not body.url.startswith(('http://', 'https://')):
        raise ValueError('The link must start with http:// or https://.')
    values = {**body.model_dump(), 'applied_on': None if body.stage == 'To apply' else dt.date.today()}
    with session() as s:
        return change(actions.change(s, 'application', None, values, 'application',
                                     f'Added: {body.title} at {body.company}'))


@router.patch('/applications/{application_id}')
def edit(application_id: int, patch: ApplicationPatch) -> Change:
    fields = {k: v for k, v in patch.model_dump(exclude_unset=True).items() if v is not None}
    with session() as s:
        row = s.get(Application, application_id)
        if row is None:
            raise actions.NotFound('No such application.')
        if row.applied_on is None and fields.get('stage') not in (None, 'To apply'):
            fields['applied_on'] = dt.date.today()
        label = f"{fields.get('stage', 'Changed')}: {row.title} at {row.company}"
        return change(actions.change(s, 'application', application_id, fields, 'application', label))
