import csv
import datetime as dt
import io

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from ...db.models import Reminder
from ...db.session import session
from ...exports.plan import schedule
from ...reminders import calendar_csv, ics
from ...service import actions, state
from ..schemas import Change, change

router = APIRouter(tags=['reminders'])


class ReminderItem(BaseModel):
    id: int
    due: dt.date | None
    title: str
    notes: str
    person_key: str | None
    person_name: str | None
    done: bool


class NewReminder(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due: dt.date | None = None
    notes: str = Field('', max_length=2000)
    person_key: str | None = None


class ReminderPatch(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    due: dt.date | None = None
    notes: str | None = Field(None, max_length=2000)
    done: bool | None = None


@router.get('/reminders')
def reminders() -> list[ReminderItem]:
    people = state.current().by_key
    with session() as s:
        rows = s.scalars(select(Reminder).order_by(Reminder.done, Reminder.due.asc().nulls_last(), Reminder.id))
        return [ReminderItem(id=r.id, due=r.due, title=r.title, notes=r.notes, person_key=r.person_key,
                     person_name=people[r.person_key]['name'] if r.person_key in people else None, done=r.done)
                for r in rows]


@router.post('/reminders')
def add(body: NewReminder) -> Change:
    with session() as s:
        return change(actions.change(s, 'reminder', None, body.model_dump(), 'reminder', f'Added: {body.title}'))


@router.patch('/reminders/{reminder_id}')
def edit(reminder_id: int, patch: ReminderPatch) -> Change:
    fields = {k: v for k, v in patch.model_dump(exclude_unset=True).items() if v is not None or k == 'due'}
    with session() as s:
        row = s.get(Reminder, reminder_id)
        if row is None:
            raise actions.NotFound('No such reminder.')
        label = f"{'Finished' if fields.get('done') else 'Changed'}: {row.title}"
        return change(actions.change(s, 'reminder', reminder_id, fields, 'reminder', label))


def _events():
    """The next 7 days of sittings, then your own dated reminders."""
    current, today = state.current(), dt.date.today()
    plan = schedule(current.people, today, current.templates, days=7)
    events = calendar_csv.events(current.people, today, plan)
    with session() as s:
        mine = s.scalars(select(Reminder).where(~Reminder.done, Reminder.due >= today))
        seen = {(e['Start Date'], e['Subject']) for e in events}
        for r in mine:
            event = calendar_csv._event(r.due, r.title, r.notes)
            if (event['Start Date'], event['Subject']) not in seen:
                events.append(event)
    return events


def _download(text, name, kind):
    return Response(text, media_type=kind, headers={'Content-Disposition': f'attachment; filename="{name}"'})


@router.get('/reminders/calendar.ics', response_class=Response)
def calendar_ics():
    return _download(ics.calendar(_events()), 'outreach.ics', 'text/calendar')


@router.get('/reminders/calendar.csv', response_class=Response)
def calendar_google():
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=calendar_csv.FIELDS)
    writer.writeheader()
    writer.writerows(_events())
    return _download(out.getvalue(), 'reminders.csv', 'text/csv')
