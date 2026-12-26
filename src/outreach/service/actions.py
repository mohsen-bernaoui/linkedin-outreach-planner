"""Changes you make. Each one is recorded, so it can be undone."""
import datetime as dt

from sqlalchemy import select

from ..db import store
from ..db.models import Activity, Application, PersonEdit, Reminder, Setting, Template
from ..exports.plan import FOLLOW_UP_TO
from . import state as states

ENTITIES = {'person': (PersonEdit, 'key', str), 'application': (Application, 'id', int),
            'reminder': (Reminder, 'id', int), 'template': (Template, 'key', str), 'setting': (Setting, 'name', str)}


class Conflict(Exception):
    pass


class NotFound(Exception):
    pass


def _snapshot(row):
    return {c.name: store.jsonable(getattr(row, c.name)) for c in row.__table__.columns}


def _revive(model, data):
    out = {}
    for column in model.__table__.columns:
        value = data[column.name]
        if value is not None and column.type.python_type is dt.date:
            value = dt.date.fromisoformat(value)
        out[column.name] = value
    return out


def change(s, entity, entity_id, values, kind, label, detail=None):
    """Create or update one row. values=None deletes it. Returns the activity."""
    model, key, cast = ENTITIES[entity]
    row = None if entity_id is None else s.get(model, cast(entity_id), with_for_update=True)
    before = _snapshot(row) if row else None
    if values is None:
        s.delete(row)
        row = None
    elif row is None:
        row = model(**values) if entity_id is None else model(**{key: cast(entity_id)}, **values)
        s.add(row)
    else:
        for name, value in values.items():
            setattr(row, name, value)
    s.flush()
    activity = Activity(at=dt.datetime.now(), kind=kind, entity=entity,
                        entity_id=str(entity_id if row is None else getattr(row, key)), label=label,
                        before=before, after=_snapshot(row) if row else None, detail=detail)
    s.add(activity)
    store.bump(s)
    return activity


def undo(s, activity_id):
    a = s.get(Activity, activity_id, with_for_update=True)
    if a is None:
        raise NotFound('That change does not exist.')
    if a.undone:
        return a
    newer = s.scalars(select(Activity.id).where(Activity.entity == a.entity, Activity.entity_id == a.entity_id,
                                                Activity.id > a.id, ~Activity.undone).limit(1)).first()
    if newer:
        raise Conflict('Undo the newer change first.')
    model, key, cast = ENTITIES[a.entity]
    row = s.get(model, cast(a.entity_id))
    if a.before is None:
        if row:
            s.delete(row)
    else:
        data = _revive(model, a.before)
        if row is None:
            s.add(model(**data))
        else:
            for name, value in data.items():
                setattr(row, name, value)
    a.undone = True
    store.bump(s)
    return a


# --- people -------------------------------------------------------------------------------------

def person(key):
    found = states.current().by_key.get(key)
    if found is None:
        raise NotFound('No such person.')
    return found


def edit_person(s, key, changes, kind='edit', label=None, detail=None):
    """changes: {field: value}. A field set to None is cleared, not forgotten."""
    p = person(key)
    row = s.get(PersonEdit, key)
    fields = dict(row.fields) if row else {}
    for name, value in changes.items():
        if name == 'status':
            fields['auto_status'] = p['auto_status']
        fields[name] = store.jsonable(value)
    return change(s, 'person', key, {'fields': fields}, kind, label or f"Changed {p['name']}", detail)


def mark_sent(s, key, message_kind, message, attached):
    p, today = person(key), dt.date.today()
    changes = {'status': FOLLOW_UP_TO.get(p['status'], p['status']), 'last': today, 'remind': None,
               'skipped_until': None}
    if p['status'] == 'To contact':
        changes['first_sent'] = today
    if attached:
        changes['resume_sent'] = f"{p['resume']} {p['lang']}"
    return edit_person(s, key, changes, 'sent', f"Sent to {p['name']}",
                       {'kind': message_kind, 'message': message})


def skip_today(s, key):
    return edit_person(s, key, {'skipped_until': dt.date.today() + dt.timedelta(days=1)}, 'skip',
                       f"Skipped {person(key)['name']} for today")


def dont_contact(s, key):
    return edit_person(s, key, {'status': 'Skip', 'remind': None}, 'edit', f"Don't contact {person(key)['name']}")


def postpone(s, key, days):
    return edit_person(s, key, {'remind': dt.date.today() + dt.timedelta(days=days)}, 'edit',
                       f"Postponed {person(key)['name']} by {days} day{'s' * (days != 1)}")
