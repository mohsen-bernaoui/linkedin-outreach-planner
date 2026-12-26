"""The API on a throwaway database with a made-up export."""
import csv
import datetime as dt
import os

import pytest

if not os.environ.get('TEST_DATABASE_URL'):
    pytest.skip('set TEST_DATABASE_URL to run the app tests', allow_module_level=True)
os.environ['DATABASE_URL'] = os.environ['TEST_DATABASE_URL']

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from outreach import config  # noqa: E402
from outreach.api.app import app  # noqa: E402
from outreach.db import backup, importer  # noqa: E402
from outreach.db.session import engine, upgrade  # noqa: E402

ME = 'https://www.linkedin.com/in/me'
TODAY = dt.date.today()
PEOPLE = [('Alice', 'Martin', 'Technical Recruiter', 'Acme'), ('Bruno', 'Petit', 'CTO', 'Acme'),
          ('Chloé', 'Durand', 'Founder & CEO', 'Studio'), ('Dan', 'Weiss', 'Software Engineer', 'Globex'),
          ('Eve', 'Long' + 'name' * 20, 'HR Manager', 'Initech')]


def url(first):
    return f'https://www.linkedin.com/in/{first.lower()}'


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def make_export(extra=()):
    folder = config.EXPORTS / f'{TODAY:%m-%d-%Y}'
    write_csv(folder / 'Connections.csv',
              ['First Name', 'Last Name', 'URL', 'Email Address', 'Company', 'Position', 'Connected On'],
              [(f, l, url(f), '', c, p, f'{TODAY:%d %b %Y}') for f, l, p, c in [*PEOPLE, *extra]])
    sent = dt.datetime.combine(TODAY - dt.timedelta(days=1), dt.time(10))
    header = ['CONVERSATION ID', 'FROM', 'SENDER PROFILE URL', 'TO', 'RECIPIENT PROFILE URLS', 'DATE', 'CONTENT',
              'FOLDER']
    write_csv(folder / 'messages.csv', header, [
        ('c1', 'Me', ME, 'Bruno Petit', url('Bruno'), f'{sent:%Y-%m-%d %H:%M:%S} UTC', 'Hello Bruno', 'INBOX'),
        ('c1', 'Bruno Petit', url('Bruno'), 'Me', ME, f'{sent + dt.timedelta(hours=1):%Y-%m-%d %H:%M:%S} UTC',
         'Please send your CV', 'INBOX'),
        ('c2', 'Me', ME, 'Dan Weiss', url('Dan'), f'{sent:%Y-%m-%d %H:%M:%S} UTC', 'Hi Dan', 'INBOX'),
    ])


@pytest.fixture(scope='module')
def client():
    with engine().begin() as c:
        c.execute(text('DROP SCHEMA public CASCADE'))
        c.execute(text('CREATE SCHEMA public'))
    make_export()
    upgrade()
    importer.run(lambda _: None)
    with TestClient(app, base_url='http://localhost', headers={'x-app': 'outreach'}) as test_client:
        yield test_client


def find(client, name):
    return client.get('/api/people', params={'q': name}).json()['items'][0]


def test_import_and_search(client):
    assert client.get('/api/people').json()['total'] == len(PEOPLE)
    assert find(client, 'bruno')['status'] == 'Replied'
    assert find(client, 'chloé durand')['company'] == 'Studio'
    assert client.get('/api/search', params={'q': 'acme'}).json()['companies'][0]['contacts'] == 2


def test_requests_from_other_sites_are_refused(client):
    assert client.post('/api/today/pause', headers={'x-app': ''}).status_code == 403
    assert client.get('/api/today', headers={'host': 'evil.example'}).status_code == 400


def test_mark_sent_counts_follows_up_and_undoes(client):
    key = find(client, 'alice')['key']
    queue = client.get('/api/today').json()['queue']
    item = next(m for m in queue if m['key'] == key)
    assert item['name'] == 'Alice Martin' and 'Alice' in item['message'] and '{' not in item['message']

    made = client.post('/api/person/sent', params={'key': key},
                       json={'kind': item['kind'], 'message': item['message'], 'attached': True}).json()
    today = client.get('/api/today').json()
    assert today['sent_today'] == 1 and key not in [m['key'] for m in today['queue']]
    detail = client.get('/api/person', params={'key': key}).json()
    assert detail['person']['status'] == 'Sent' and detail['resume_sent']
    assert detail['preview']['due'] == str(TODAY + dt.timedelta(days=config.FOLLOWUP_1_DAYS))
    assert key in [m['key'] for m in client.get('/api/followups', params={'days': 30}).json()]

    assert client.post(f"/api/activities/{made['id']}/undo").status_code == 200
    assert find(client, 'alice')['status'] == 'To contact'
    assert client.get('/api/today').json()['sent_today'] == 0


def test_times_say_their_zone(client):
    today = client.get('/api/today').json()
    person = today['queue'][0]
    client.post('/api/person/sent', params={'key': person['key']},
                json={'kind': person['action'], 'message': person['message']})
    sent_at = dt.datetime.fromisoformat(client.get('/api/today').json()['last_sent_at'])
    assert abs(dt.datetime.now(dt.UTC) - sent_at) < dt.timedelta(minutes=1)


def test_edit_survives_a_new_import(client):
    key = find(client, 'chloé')['key']
    client.patch('/api/person', params={'key': key}, json={'notes': 'met at a meetup', 'group_priority': 'A'})
    make_export(extra=[('Farah', 'Ben', 'Recruiter', 'Acme')])
    summary = importer.run(lambda _: None)
    assert summary['new_people'] == 1
    after = client.get('/api/person', params={'key': key}).json()
    assert after['notes'] == 'met at a meetup' and after['person']['priority'] == 'A'
    assert client.get('/api/people').json()['total'] == len(PEOPLE) + 1


def test_older_change_cannot_be_undone_first(client):
    key = find(client, 'dan')['key']
    first = client.patch('/api/person', params={'key': key}, json={'notes': 'one'}).json()
    client.patch('/api/person', params={'key': key}, json={'notes': 'two'})
    assert client.post(f"/api/activities/{first['id']}/undo").status_code == 409


def test_bad_input_is_refused(client):
    key = find(client, 'dan')['key']
    assert client.patch('/api/person', params={'key': key}, json={'status': 'Nonsense'}).status_code == 422
    assert client.patch('/api/person', params={'key': 'nobody'}, json={'notes': 'x'}).status_code == 404
    assert client.get('/api/documents/file/..%2F..%2F.env').status_code == 404
    assert client.post('/api/data/upload', files={'file': ('a.zip', b'not a zip')}).status_code == 400


def test_templates_change_the_message(client):
    client.put('/api/templates', json={'key': 'Recruiter|EN', 'message': 'Hello {name}, a test line.'})
    templates = {t['key']: t for t in client.get('/api/templates').json()}
    assert templates['Recruiter|EN']['edited']
    preview = client.post('/api/templates/preview',
                          json={'key': 'Recruiter|EN', 'message': 'Hello {name}, a test line.'}).json()
    assert preview['words'] == 5
    client.put('/api/templates', json={'key': 'Recruiter|EN', 'message': None})
    assert not {t['key']: t for t in client.get('/api/templates').json()}['Recruiter|EN']['edited']


def test_reminders_and_calendar(client):
    client.post('/api/reminders', json={'title': 'Call Sam, then note it', 'due': str(TODAY)})
    assert client.get('/api/today').json()['reminders_due'] == 1
    ics = client.get('/api/reminders/calendar.ics').text
    assert 'BEGIN:VALARM' in ics and 'Call Sam\\, then note it' in ics
    assert max(len(line.encode()) for line in ics.split('\r\n')) <= 75


def test_applications_and_progress(client):
    client.post('/api/applications', json={'company': 'Acme', 'title': 'Developer'})
    card = client.get('/api/applications').json()[0]
    assert card['contact_count'] >= 2
    client.patch(f"/api/applications/{card['id']}", json={'stage': 'Interview'})
    assert client.get('/api/applications').json()[0]['stage'] == 'Interview'
    charts = client.get('/api/progress').json()['charts']
    assert {c['key'] for c in charts} >= {'groups', 'funnel', 'reply_rate', 'applications'}


def test_every_read_page_answers(client):
    for path in ('today', 'people/facets', 'replies', 'reminders', 'templates', 'jobs', 'companies', 'documents',
                 'data', 'data/tables', 'data/missing-titles', 'settings', 'help'):
        assert client.get(f'/api/{path}').status_code == 200, path


def test_backup_restores_your_edits(client):
    path = backup.save('test.json')
    key = find(client, 'chloé')['key']
    client.patch('/api/person', params={'key': key}, json={'notes': 'changed after the backup'})
    backup.restore(path)
    assert client.get('/api/person', params={'key': key}).json()['notes'] == 'met at a meetup'
    assert client.post('/api/reminders', json={'title': 'ids continue'}).status_code == 200
