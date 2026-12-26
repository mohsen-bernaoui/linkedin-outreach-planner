from fastapi import APIRouter
from pydantic import BaseModel

from ...service import state
from ..schemas import Person, person
from .companies import Company, companies_of
from .jobs import Job, jobs_of
from .people import matching

router = APIRouter(tags=['search'])


class Found(BaseModel):
    people: list[Person]
    companies: list[Company]
    jobs: list[Job]


@router.get('/search')
def search(q: str) -> Found:
    if len(q.strip()) < 2:
        return Found(people=[], companies=[], jobs=[])
    current, text = state.current(), q.strip().casefold()
    people = []
    for p in matching(current.people, q):
        people.append(person(p))
        if len(people) == 8:
            break
    return Found(people=people, companies=[c for c in companies_of(current) if text in c.name.casefold()][:5],
                 jobs=[j for j in jobs_of(current) if text in f'{j.title} {j.company}'.casefold()][:5])
