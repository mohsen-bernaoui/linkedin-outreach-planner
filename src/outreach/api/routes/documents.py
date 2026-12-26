from typing import Literal

from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ...db.session import session
from ...service import actions, documents, tasks
from ..schemas import Local, Task

router = APIRouter(tags=['documents'])


class File(BaseModel):
    name: str
    kind: str
    updated: Local


class Content(BaseModel):
    text: str
    edited: bool


class Text(BaseModel):
    text: str = Field(max_length=200_000)


class Letter(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    city: str = Field('', max_length=120)
    role: str = Field('', max_length=160)
    reason: str = Field('', max_length=600)
    track: Literal['AI', 'FullStack', 'Java']
    language: Literal['EN', 'FR']


class Made(BaseModel):
    pdf: str
    docx: str


@router.get('/documents')
def files() -> list[File]:
    return [File(**f) for f in documents.files()]


@router.get('/documents/file/{name:path}', response_class=FileResponse)
def download(name: str):
    try:
        path = documents.path_of(name)
    except FileNotFoundError:
        raise actions.NotFound('That file is not there yet. Make the documents again.') from None
    return FileResponse(path, filename=path.name)


@router.get('/documents/content')
def content() -> Content:
    with session() as s:
        text, edited = documents.source(s)
    return Content(text=text, edited=edited)


@router.put('/documents/content')
def save(body: Text) -> Content:
    documents.check(body.text)
    with session() as s:
        actions.change(s, 'setting', 'resume_content', {'value': body.text}, 'document', 'Changed the resume text')
    return Content(text=body.text, edited=True)


@router.delete('/documents/content')
def reset() -> Content:
    """Back to the text in data/resumes/."""
    with session() as s:
        actions.change(s, 'setting', 'resume_content', {'value': ''}, 'document', 'Reset the resume text')
    return content()


@router.post('/documents/regenerate')
def regenerate() -> Task:
    def job(say):
        with session() as s:
            documents.regenerate(s, say)

    return Task(**tasks.start('documents', job))


@router.post('/documents/letter')
def letter(body: Letter) -> Made:
    values = {k: getattr(body, k).strip() for k in ('company', 'city', 'role', 'reason')}
    with session() as s:
        stem = documents.cover_letter(s, body.track, body.language, values)
    return Made(pdf=f'{stem}.pdf', docx=f'{stem}.docx')
