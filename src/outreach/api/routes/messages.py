from fastapi import APIRouter
from pydantic import BaseModel, Field

from ...db.session import session
from ...messages.render import load, render
from ...service import actions, state
from ..schemas import Change, change

router = APIRouter(tags=['messages'])


class Template(BaseModel):
    key: str
    kind: str
    language: str
    message: str
    default: str
    edited: bool


class Save(BaseModel):
    key: str
    message: str | None = Field(None, max_length=4000)     # None: back to the original


class Preview(BaseModel):
    key: str
    message: str = Field(max_length=4000)
    person_key: str | None = None


class Text(BaseModel):
    text: str
    person: str
    words: int


@router.get('/templates')
def templates() -> list[Template]:
    current, defaults = state.current(), load()
    out = []
    for key, default in defaults.items():
        kind, language = key.split('|')
        out.append(Template(key=key, kind=kind, language=language, message=current.templates[key], default=default,
                            edited=key in current.template_overrides))
    return out


@router.put('/templates')
def save(body: Save) -> Change:
    defaults = load()
    if body.key not in defaults:
        raise actions.NotFound('No such message.')
    text = (body.message or '').strip()
    reset = not text or text == defaults[body.key]
    label = f"{'Reset' if reset else 'Changed'} the {body.key.replace('|', ' ')} message"
    with session() as s:
        exists = body.key in state.current().template_overrides
        if reset and not exists:
            raise ValueError('That message is already the original.')
        return change(actions.change(s, 'template', body.key, None if reset else {'message': text}, 'template', label))


@router.post('/templates/preview')
def preview(body: Preview) -> Text:
    current = state.current()
    kind, language = body.key.split('|')
    if body.person_key:
        p = actions.person(body.person_key)
    else:
        p = next((p for p in current.people if p['base_type'] == kind and p['lang'] == language and p['company']),
                 None)
    fields = {k: (p or {}).get(k, '') for k in ('company', 'job', 'skill1', 'skill2', 'project', 'month', 'year')}
    text = render({body.key: body.message}, kind, language, name=p['first'] if p else 'Sam', **fields)
    return Text(text=text, person=p['name'] if p else 'Sam (example)', words=len(text.split()))
