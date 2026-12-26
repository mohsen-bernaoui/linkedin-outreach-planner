"""`watch`: import new files by itself, look up titles daily, search jobs weekly, back up your edits daily."""
import datetime as dt
import json
import os
import time

from . import config
from .db import backup, importer
from .db.session import upgrade
from .enrich import cli as enrich
from .enrich import store
from .enrich.providers import PROVIDERS, Exhausted

WATCHED_FILES = ('JOBS', 'ENRICHMENT', 'FOLLOWUPS', 'REPLY_LABELS')


def signature():
    """Changes whenever an input file changes."""
    paths = [getattr(config, name) for name in WATCHED_FILES]
    for folder in (config.INBOX, config.EXPORTS, config.UPLOADS):
        if folder.exists():
            paths += [p for p in folder.rglob('*') if p.is_file() and not p.name.startswith(('.', '~$'))]
    out = []
    for path in sorted(set(paths)):
        try:
            stat = path.stat()
        except OSError:
            continue
        out.append(f'{path}|{stat.st_size}|{int(stat.st_mtime)}')
    return '\n'.join(out)


def say(text):
    print(f'{dt.datetime.now():%d %b %H:%M:%S} {text}', flush=True)


def lookups():
    """Only providers you have already tried by hand, so nothing is sent in bulk untested."""
    found = store.load(config.ENRICHMENT)
    for name in PROVIDERS:
        if not any(name in row.get('tried', {}) for row in found.values()):
            continue
        if not os.environ.get(PROVIDERS[name].KEY):
            continue
        try:
            saved, missing = enrich.look_up(name, config.DAILY_LOOKUPS, say)
            say(f'Lookups with {name}: {saved} found, {missing} without data.')
        except Exhausted as exc:
            say(str(exc))


def due(state, key, days):
    last = state.get(key, '')
    return not last or (dt.date.today() - dt.date.fromisoformat(last)).days >= days


def scheduled(state):
    for key, days, job in (('backup', 1, backup.save), ('lookups', 1, lookups),):
        if not due(state, key, days):
            continue
        state[key] = dt.date.today().isoformat()    # before running: a failure waits for the next slot
        write_state(state)
        try:
            job()
        except (Exception, SystemExit) as exc:
            say(f'{key} failed: {exc}')


def write_state(state):
    config.WATCH_STATE.parent.mkdir(parents=True, exist_ok=True)
    config.WATCH_STATE.write_text(json.dumps(state), encoding='utf-8')


def step(state, seen):
    """One look. `seen` is the signature of the previous look: a file still being copied changes between two."""
    now = signature()
    if now == state.get('built') or now != seen:
        return now
    try:
        importer.run(say)
    except (Exception, SystemExit) as exc:
        say(f'Import failed: {exc}')
    state['built'] = now
    write_state(state)
    return now


def main():
    upgrade()
    state = json.loads(config.WATCH_STATE.read_text(encoding='utf-8')) if config.WATCH_STATE.exists() else {}
    say(f'Watching {config.INBOX} and {config.UPLOADS}.')
    seen = signature()
    while True:
        scheduled(state)
        time.sleep(config.WATCH_SECONDS)
        seen = step(state, seen)
