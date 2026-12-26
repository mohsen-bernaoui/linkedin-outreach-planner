"""Facts plus your edits, for the parts that read your files: workbook, CSVs and lookups."""
from ..db import importer, store
from ..db.session import session
from ..people.assemble import collect, rank
from . import limits
from .edits import apply_edit


def load(jobs, saved=()):
    """The pipeline's data with your app edits applied, plus your templates."""
    importer.ensure()
    with session() as s:
        limits.apply(store.settings(s))
        edits, templates = store.edits(s), store.template_overrides(s)
    data = collect(jobs, saved)
    for p in data['people']:
        p.setdefault('skipped_until', None)
        apply_edit(p, edits.get(p['key']))
    rank(data)
    data['previous'] = {'people': data['previous']['people'], 'templates': templates, 'settings': {}}
    return data
