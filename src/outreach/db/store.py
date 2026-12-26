"""Small reads and writes used everywhere."""
import datetime as dt
import math

from sqlalchemy import select

from .models import Fact, PersonEdit, Setting, Template


def jsonable(value):
    """Dates become text, pandas and numpy values become plain ones."""
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [jsonable(v) for v in value]
    if hasattr(value, 'item'):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return ''
    if isinstance(value, (dt.date, dt.datetime)):
        return None if value != value else value.isoformat()      # NaT is not equal to itself
    return value


def setting(s, name, default=None):
    row = s.get(Setting, name)
    return default if row is None else row.value


def set_setting(s, name, value):
    row = s.get(Setting, name)
    if row is None:
        s.add(Setting(name=name, value=value))
    else:
        row.value = value
    s.flush()


def version(s):
    return setting(s, 'data_version', 0)


def bump(s):
    """Tell the app that what it has in memory is stale."""
    row = s.get(Setting, 'data_version', with_for_update=True)
    if row is None:
        s.add(Setting(name='data_version', value=1))
    else:
        row.value = row.value + 1
    s.flush()


def settings(s):
    return {row.name: row.value for row in s.scalars(select(Setting))}


def edits(s):
    return {row.key: row.fields for row in s.scalars(select(PersonEdit))}


def template_overrides(s):
    return {row.key: row.message for row in s.scalars(select(Template))}


def fact(s, name, default):
    row = s.get(Fact, name)
    return default if row is None else row.data
