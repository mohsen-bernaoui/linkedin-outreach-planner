"""Tables. An import replaces the facts and never touches what you typed."""
import datetime as dt

from sqlalchemy import ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {str: Text, dict: JSONB(none_as_null=True), list: JSONB}


# --- facts, replaced by each import -----------------------------------------------------------

class Person(Base):
    __tablename__ = 'people'
    key: Mapped[str] = mapped_column(primary_key=True)
    seq: Mapped[int]                       # group, priority, newest first
    data: Mapped[dict]                     # the record from people/assemble.py, without your edits


class Conversation(Base):
    __tablename__ = 'conversations'
    id: Mapped[str] = mapped_column(primary_key=True)
    person_key: Mapped[str] = mapped_column(index=True)
    other_name: Mapped[str]
    started: Mapped[dt.date]
    started_by_me: Mapped[bool]
    replied: Mapped[bool]
    waiting_on_me: Mapped[bool]
    reply_text: Mapped[str]


class Message(Base):
    __tablename__ = 'messages'
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey('conversations.id', ondelete='CASCADE'), index=True)
    sent_at: Mapped[dt.datetime]
    mine: Mapped[bool]
    sender: Mapped[str]
    content: Mapped[str]


class Fact(Base):
    """One named blob from the last import: jobs, saved jobs, invitations, endorsers, summary."""
    __tablename__ = 'facts'
    name: Mapped[str] = mapped_column(primary_key=True)
    data: Mapped[dict] = mapped_column(JSONB)


class ExportTable(Base):
    __tablename__ = 'export_tables'
    name: Mapped[str] = mapped_column(primary_key=True)
    source: Mapped[str]
    date: Mapped[dt.date]
    header: Mapped[list]
    size: Mapped[int]


class ExportRow(Base):
    __tablename__ = 'export_rows'
    id: Mapped[int] = mapped_column(primary_key=True)
    table_name: Mapped[str] = mapped_column(ForeignKey('export_tables.name', ondelete='CASCADE'), index=True)
    cells: Mapped[list]


class Import(Base):
    __tablename__ = 'imports'
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[dt.datetime] = mapped_column(default=dt.datetime.now, server_default=func.now())  # app's zone
    export_date: Mapped[dt.date]
    summary: Mapped[dict]


# --- yours ------------------------------------------------------------------------------------

class PersonEdit(Base):
    __tablename__ = 'person_edits'
    key: Mapped[str] = mapped_column(primary_key=True)     # no foreign key: it outlives any import
    fields: Mapped[dict]                                   # only what you set; see service/edits.py


class Application(Base):
    __tablename__ = 'applications'
    id: Mapped[int] = mapped_column(primary_key=True)
    source_key: Mapped[str | None] = mapped_column(unique=True)    # set when it came from an export
    company: Mapped[str]
    title: Mapped[str]
    url: Mapped[str] = mapped_column(default='')
    applied_on: Mapped[dt.date | None]
    resume: Mapped[str] = mapped_column(default='')
    stage: Mapped[str] = mapped_column(default='Applied')
    notes: Mapped[str] = mapped_column(default='')


class Reminder(Base):
    """Dated: a reminder. Undated: a to-do."""
    __tablename__ = 'reminders'
    id: Mapped[int] = mapped_column(primary_key=True)
    due: Mapped[dt.date | None]
    title: Mapped[str]
    notes: Mapped[str] = mapped_column(default='')
    person_key: Mapped[str | None]
    done: Mapped[bool] = mapped_column(default=False)


class Template(Base):
    __tablename__ = 'templates'
    key: Mapped[str] = mapped_column(primary_key=True)     # 'Recruiter|EN'
    message: Mapped[str]


class Setting(Base):
    __tablename__ = 'settings'
    name: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)             # any JSON value


class Activity(Base):
    """Every change you made, so it can be undone and counted."""
    __tablename__ = 'activities'
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[dt.datetime]
    kind: Mapped[str] = mapped_column(index=True)
    entity: Mapped[str]
    entity_id: Mapped[str] = mapped_column(index=True)
    label: Mapped[str]
    before: Mapped[dict | None]
    after: Mapped[dict | None]
    detail: Mapped[dict | None]
    undone: Mapped[bool] = mapped_column(default=False)
