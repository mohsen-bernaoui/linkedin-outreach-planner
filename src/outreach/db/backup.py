"""Save and restore what only the database holds: your edits, reminders, templates and history."""
import datetime as dt
import json
import sys

from sqlalchemy import delete, insert, select, text

from .. import config
from . import store
from .models import Activity, Application, PersonEdit, Reminder, Setting, Template
from .session import session, upgrade

TABLES = (PersonEdit, Application, Reminder, Template, Setting, Activity)


def save(name=None):
    """One JSON file per day; the newest BACKUPS_KEPT are kept."""
    config.DB_BACKUPS.mkdir(parents=True, exist_ok=True)
    path = config.DB_BACKUPS / (name or f'{dt.date.today().isoformat()}.json')
    with session() as s:
        data = {m.__tablename__: [store.jsonable({c.name: getattr(row, c.name) for c in m.__table__.columns})
                                  for row in s.scalars(select(m))] for m in TABLES}
    partial = path.with_suffix('.tmp')
    partial.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    partial.replace(path)
    for old in sorted(config.DB_BACKUPS.glob('????-??-??.json'))[:-config.BACKUPS_KEPT]:
        old.unlink()
    return path


def _value(column, value):
    if value is None:
        return None
    if column.type.python_type is dt.date:
        return dt.date.fromisoformat(value)
    if column.type.python_type is dt.datetime:
        return dt.datetime.fromisoformat(value)
    return value


def restore(path):
    """Replace your edits with the ones in a backup file. Facts from your exports are not touched."""
    data = json.loads(path.read_text(encoding='utf-8'))
    with session() as s:
        version = store.version(s)
        for model in TABLES:
            s.execute(delete(model))
            rows = [{c.name: _value(c, r[c.name]) for c in model.__table__.columns} for r in data[model.__tablename__]]
            if rows:
                s.execute(insert(model), rows)
            if 'id' in model.__table__.columns:       # new rows continue after the restored ids
                s.execute(text(f"SELECT setval(pg_get_serial_sequence('{model.__tablename__}', 'id'), "
                               f'coalesce(max(id), 0) + 1, false) FROM {model.__tablename__}'))
        store.set_setting(s, 'data_version', version + 1)


def main():
    """`backup` writes one now; `restore <file>` brings one back."""
    upgrade()
    if len(sys.argv) > 1:
        chosen = config.DB_BACKUPS / sys.argv[1]
        if not chosen.is_file():
            raise SystemExit(f'No backup named {sys.argv[1]} in {config.DB_BACKUPS}.')
        kept = save(f'before-restore-{dt.datetime.now():%Y-%m-%d-%H%M%S}.json')
        restore(chosen)
        print(f'Restored {sys.argv[1]}. What you had before is in {kept.name}.')
    else:
        print(f'Saved {save()}')
