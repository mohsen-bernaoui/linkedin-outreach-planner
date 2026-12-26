from fastapi import APIRouter, Query
from pydantic import BaseModel

from ...db.session import session
from ...service import progress, state

router = APIRouter(tags=['progress'])


class Chart(BaseModel):
    key: str
    title: str
    kind: str
    series: list[str]
    note: str
    percent: bool
    rows: list[dict[str, str | int]]


class Week(BaseModel):
    label: str
    now: int
    before: int


class Progress(BaseModel):
    week: list[Week]
    charts: list[Chart]


@router.get('/progress')
def view(months: int = Query(12, ge=3, le=36)) -> Progress:
    current = state.current()
    with session() as s:
        return Progress(week=progress.week_review(s, current), charts=progress.charts(s, current, months))
