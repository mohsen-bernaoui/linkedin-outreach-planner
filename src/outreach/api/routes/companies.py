from collections import Counter

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ... import config
from ...people.score import company_key
from ...service import state
from ..schemas import Person, person
from .applications import Card, applications
from .jobs import Job, jobs_of

router = APIRouter(tags=['companies'])


class Company(BaseModel):
    key: str
    name: str
    contacts: int
    messaged: int
    replied: int
    jobs: int
    applications: int


class CompanyPage(BaseModel):
    total: int
    items: list[Company]


class CompanyDetail(BaseModel):
    name: str
    contacts: list[Person]
    jobs: list[Job]
    applications: list[Card]


def companies_of(current):
    names, people, sent, replied = {}, Counter(), Counter(), Counter()
    for p in current.people:
        key = company_key(p['company'])
        if not key:
            continue
        names.setdefault(key, p['company'])
        people[key] += 1
        sent[key] += p['status'] not in config.NOT_SENT
        replied[key] += bool(p['outcome'])
    postings = Counter(company_key(j.get('company')) for j in current.jobs + current.saved_jobs)
    applied = Counter(company_key(a['company']) for a in current.applications)
    for a in current.applications:
        names.setdefault(company_key(a['company']), a['company'])
    names.pop('', None)
    out = [Company(key=k, name=n, contacts=people[k], messaged=sent[k], replied=replied[k], jobs=postings[k],
                   applications=applied[k]) for k, n in names.items()]
    out.sort(key=lambda c: (-c.jobs, -c.applications, -c.contacts, c.name))
    return out


@router.get('/companies')
def companies(q: str = '', page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200)) -> CompanyPage:
    found = [c for c in companies_of(state.current()) if q.casefold() in c.name.casefold()]
    return CompanyPage(total=len(found), items=found[(page - 1) * size:page * size])


@router.get('/company')
def company(key: str) -> CompanyDetail:
    current = state.current()
    people = [p for p in current.people if company_key(p['company']) == key]
    postings = [j for j in jobs_of(current) if company_key(j.company) == key]
    mine = [a for a in applications() if company_key(a.company) == key]
    name = people[0]['company'] if people else mine[0].company if mine else postings[0].company if postings else key
    return CompanyDetail(name=name, contacts=[person(p) for p in people[:100]], jobs=postings, applications=mine)
