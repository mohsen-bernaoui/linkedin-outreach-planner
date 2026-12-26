"""Run the existing pipeline over your files and store the result. Your edits are left alone."""
import datetime as dt

from sqlalchemy import delete, insert, select, text

from .. import config
from ..jobs.flags import assess
from ..analysis.conversations import me_url, when
from ..enrich import store as enrichment
from ..ingest import export, export_files
from ..ingest.export import url_key
from ..people.assemble import collect
from ..workbook.build import read_json
from . import seed, store
from .models import (Application, Conversation, ExportRow, ExportTable, Fact, Import, Message, Person)
from .session import session


def _people(s, records):
    old = {row.key: row.data for row in s.scalars(select(Person))}
    s.execute(delete(Person))
    s.execute(insert(Person), [{'key': p['key'], 'seq': i, 'data': store.jsonable(p)} for i, p in enumerate(records)])
    if not old:
        return {'new_people': 0, 'job_changes': []}
    changes = []
    for p in records:
        before = old.get(p['key'])
        if not before:
            continue
        was, now = (before.get('position'), before.get('company')), (p['position'], p['company'])
        if was[0] and was != now:
            changes.append({'key': p['key'], 'name': p['name'], 'was': ' @ '.join(filter(None, was)),
                            'now': ' @ '.join(filter(None, now))})
    added = [p for p in records if p['key'] not in old]
    return {'new_people': len(added), 'new_names': [{'key': p['key'], 'name': p['name']} for p in added[:50]],
            'job_changes': changes[:100]}


def _conversations(s, convs, me):
    replied = set(s.scalars(select(Conversation.id).where(Conversation.replied)))
    first_time = s.scalars(select(Conversation.id).limit(1)).first() is None
    s.execute(delete(Message))
    s.execute(delete(Conversation))
    rows, messages = {}, []
    for c in convs:
        rows[c.id] = {'id': c.id, 'person_key': url_key(c.other_url), 'other_name': c.other_name, 'started': c.started,
                      'started_by_me': c.started_by_me, 'replied': c.replied, 'waiting_on_me': bool(c.waiting_on_me),
                      'reply_text': c.reply_text()}
        messages += [{'conversation_id': c.id, 'sent_at': when(m), 'mine': url_key(m['SENDER PROFILE URL']) == me,
                      'sender': m['FROM'], 'content': m['CONTENT']} for m in c.messages]
    if rows:
        s.execute(insert(Conversation), list(rows.values()))
        s.execute(insert(Message), messages)
    new = [] if first_time else [{'key': r['person_key'], 'name': r['other_name']} for r in rows.values()
                                 if r['replied'] and r['id'] not in replied]
    return {'new_replies': new}


def _applications(s, applications):
    known = {a.source_key: a for a in s.scalars(select(Application).where(Application.source_key.is_not(None)))}
    added = 0
    for a in applications:
        key = f"{a['url']}|{a['date']}"
        facts = {'company': a['company'], 'title': a['title'], 'url': a['url'], 'applied_on': a['date'],
                 'resume': a['resume']}
        row = known.get(key)
        if row is None:
            known[key] = row = Application(source_key=key, **facts)     # stage and notes are yours afterwards
            s.add(row)
            added += 1
        else:
            for name, value in facts.items():
                setattr(row, name, value)
    return {'new_applications': added}


def _tables(s, tables):
    s.execute(delete(ExportRow))
    s.execute(delete(ExportTable))
    for t in tables:
        s.add(ExportTable(name=t.name, source=t.source, date=t.date, header=list(t.header), size=len(t.rows)))
        s.flush()
        if t.rows:
            s.execute(insert(ExportRow), [{'table_name': t.name, 'cells': list(row)} for row in t.rows])


def _facts(s, data):
    stats = data['stats']
    facts = {
        'jobs': data['jobs'], 'saved_jobs': data['saved_jobs'], 'invitations': data['invitations'],
        'endorsers': data['endorsers'],
        'summary': {'export_date': data['export_date'], 'folder': data['folder'].name, 'new': stats['new'],
                    'title_sources': list(stats['title_sources'].values())},
    }
    s.execute(delete(Fact))
    for name, value in facts.items():
        s.add(Fact(name=name, data=store.jsonable(value)))


def run(say=print):
    """Import everything. Safe to repeat."""
    say('Reading your files...')
    data = collect([assess(job) for job in read_json(config.JOBS)])
    records = data['people']
    messages = export.messages(data['folder'])
    me = me_url(messages) if messages else ''
    tables = export_files.tables(data['folder'])
    say(f'Storing {len(records):,} people...')
    with session() as s:
        s.execute(text('SELECT pg_advisory_xact_lock(4711)'))       # one import at a time
        summary = {**_people(s, records), **_conversations(s, data['conversations'], me),
                   **_applications(s, data['applications']), 'people': len(records)}
        _tables(s, tables)
        _facts(s, data)
        if not store.setting(s, 'workbook_imported'):
            summary['carried_over'] = seed.from_files(s, records)
            store.set_setting(s, 'workbook_imported', dt.date.today().isoformat())
        s.add(Import(export_date=data['export_date'], summary=store.jsonable(summary)))
        store.bump(s)
    say(f"Done: {summary['people']:,} people, {summary['new_people']} new, "
        f"{len(summary['new_replies'])} new replies.")
    return summary


def ensure():
    """Import once if the database is still empty."""
    with session() as s:
        empty = s.scalars(select(Person.key).limit(1)).first() is None
    if empty:
        run()
