"""Postings, your applications and the companies where you know someone."""
import datetime as dt

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from ...db.models import Application
from ...db.session import session
from ...people.score import company_key
from ...service import actions, state
from ...workbook.reference_sheets import contacts_by_company, job_rows
from ..schemas import Change, Person, change, person

router = APIRouter(tags=['jobs'])


class Job(BaseModel):
    url: str
    title: str
    company: str
    location: str
    fit: str
    source: str
    posted: str
    level: str
    flags: str
    skills: str
    resume: str
    poster: str
    poster_url: str
    contacts: list[Person]
    contact_count: int
    stage: str


class Url(BaseModel):
    url: str
    stage: str = 'Applied'


def jobs_of(current):
    rows = job_rows({'people': current.people, 'jobs': current.jobs, 'saved_jobs': current.saved_jobs})
    contacts = contacts_by_company({'people': current.people})
    stages = {a['url']: a['stage'] for a in current.applications if a['url']}
    out = []
    for j in rows:
        there = contacts.get(company_key(j['company']), [])
        text = {k: str(j.get(k) or '') for k in ('url', 'title', 'company', 'location', 'fit', 'source', 'posted',
                                                 'level', 'flags', 'skills', 'resume', 'poster', 'poster_url')}
        out.append(Job(**text, contacts=[person(p) for p in there[:3]], contact_count=len(there),
                       stage=stages.get(j['url'], '')))
    return out


@router.get('/jobs')
def jobs() -> list[Job]:
    return jobs_of(state.current())


@router.post('/jobs/track')
def track(body: Url) -> Change:
    """Put a posting on your applications board."""
    if body.stage not in ('To apply', 'Applied'):
        raise ValueError('Choose To apply or Applied.')
    current = state.current()
    found = next((j for j in jobs_of(current) if j.url == body.url), None)
    if not found:
        raise actions.NotFound('No such job.')
    with session() as s:
        row = s.scalars(select(Application).where(Application.url == body.url).limit(1)).first()
        values = {'stage': body.stage, 'applied_on': dt.date.today() if body.stage == 'Applied' else None}
        if row is None:
            values.update(company=found.company, title=found.title, url=found.url, resume=found.resume)
        return change(actions.change(s, 'application', row.id if row else None, values, 'application',
                                     f'{body.stage}: {found.title} at {found.company}'))
