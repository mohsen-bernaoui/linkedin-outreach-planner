"""Everyone with your edits applied, ranked. Rebuilt when the data version or the day changes."""
import datetime as dt
import threading
from dataclasses import dataclass

from sqlalchemy import select

from ..db import store
from ..db.models import Application, Person
from ..db.session import session
from ..messages.render import load as load_templates
from ..people.assemble import rank
from . import limits
from .edits import apply_edit, revive


@dataclass
class State:
    stamp: tuple
    people: list            # group, priority, newest first
    by_key: dict
    jobs: list
    saved_jobs: list
    applications: list      # newest first
    endorsers: dict
    templates: dict
    template_overrides: dict
    summary: dict


_cache = None
_lock = threading.Lock()


def _application(a):
    return {'id': a.id, 'company': a.company, 'title': a.title, 'url': a.url, 'date': a.applied_on,
            'resume': a.resume, 'stage': a.stage, 'notes': a.notes}


def build(s, stamp=()):
    limits.apply(store.settings(s))
    people = [revive(row.data) for row in s.scalars(select(Person).order_by(Person.seq))]
    edits = store.edits(s)
    for p in people:
        apply_edit(p, edits.get(p['key']))
    applications = sorted((_application(a) for a in s.scalars(select(Application))),
                          key=lambda a: a['date'] or dt.date.min, reverse=True)
    overrides = store.template_overrides(s)
    found = State(stamp, people, {p['key']: p for p in people}, store.fact(s, 'jobs', []),
                  store.fact(s, 'saved_jobs', []), applications, store.fact(s, 'endorsers', {}),
                  load_templates(overrides), overrides, store.fact(s, 'summary', {}))
    rank({'people': people, 'jobs': found.jobs, 'saved_jobs': found.saved_jobs, 'endorsers': found.endorsers,
          'applications': [a for a in applications if a['date'] and a['stage'] != 'To apply']})
    return found


def current():
    global _cache
    with _lock, session() as s:
        stamp = (store.version(s), dt.date.today())
        if _cache is None or _cache.stamp != stamp:
            _cache = build(s, stamp)
        else:
            limits.apply(store.settings(s))
        return _cache
