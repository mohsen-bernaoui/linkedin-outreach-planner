import datetime as dt
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ... import config
from ...db import store
from ...db.session import session
from ...service import actions, limits

router = APIRouter(tags=['settings'])

Segment = Literal[config.SEGMENTS]


class Values(BaseModel):
    daily_limit: int = Field(ge=1, le=50)
    followup_slots_later: int = Field(ge=0, le=50)
    first_week_end: dt.date
    followup_1_days: int = Field(ge=1, le=30)
    followup_2_days: int = Field(ge=1, le=30)
    routine_start: dt.date
    mix: list[Segment] = Field(min_length=10, max_length=10)


class Settings(BaseModel):
    values: Values
    defaults: Values
    segments: list[str]


@router.get('/settings')
def view() -> Settings:
    with session() as s:
        limits.apply(store.settings(s))
    return Settings(values=limits.current(), defaults=limits.DEFAULTS, segments=list(config.SEGMENTS))


@router.put('/settings')
def save(body: Values) -> Settings:
    values = store.jsonable(body.model_dump())
    with session() as s:
        for name, value in values.items():
            if value != store.jsonable(limits.current()[name]):
                actions.change(s, 'setting', name, {'value': value}, 'setting', f"Changed {name.replace('_', ' ')}")
    return view()
