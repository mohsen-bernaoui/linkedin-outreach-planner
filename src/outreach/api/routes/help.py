import os
import tomllib
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel

from ... import config
from ...people.score import ROLES
from .replies import Answer

router = APIRouter(tags=['help'])

DOCS = Path(os.environ.get('OUTREACH_ROOT', '/app')) / 'docs'
TITLES = {'weekly-routine': 'Weekly routine', 'linkedin-profile': 'Your LinkedIn profile',
          'interview-sheet': 'Interview sheet', 'work-permits': 'Work permits'}


class RoleAdvice(BaseModel):
    name: str
    cares: str
    lead: str
    ask: str
    avoid: str
    message: str


class Doc(BaseModel):
    name: str
    title: str
    text: str


class Help(BaseModel):
    roles: list[RoleAdvice]
    replies: list[Answer]
    docs: list[Doc]


@router.get('/help')
def view() -> Help:
    with open(config.PLAYBOOK, 'rb') as f:
        book = tomllib.load(f)
    docs = [Doc(name=name, title=title, text=(DOCS / f'{name}.md').read_text(encoding='utf-8'))
            for name, title in TITLES.items() if (DOCS / f'{name}.md').exists()]
    roles = [RoleAdvice(**r, message=ROLES.get(r['name'], ('', ''))[1]) for r in book['role']]
    return Help(roles=roles, replies=book['reply'], docs=docs)
