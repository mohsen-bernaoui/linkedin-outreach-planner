import datetime as dt
import io
import json
from pathlib import Path

import pytest

from outreach.enrich import store
from outreach.enrich.cli import run
from outreach.enrich.providers import Exhausted, Missing, Refused, Tavily, from_search_result
from outreach.jobs.flags import assess, wanted_title
from outreach.messages.render import LANGUAGES, load
from outreach.people.assemble import assign_reasons
from outreach.workbook.reference_sheets import job_row


def job(title='Full Stack Developer', description='We use React, Python and Docker.', **more):
    return assess({'title': title, 'description': description, **more})


def test_fit():
    assert job()['fit'] == 'Good'
    assert job()['skills'] == ['React', 'Python', 'Docker']
    assert job('Senior Developer')['fit'] == 'Skip'
    assert job(description='React and Python. 6+ years required.')['fit'] == 'Skip'
    assert job(description='React, Python. Fluent German.')['flags'] == ['German']
    assert job(description='React, Python. We cannot sponsor visas.')['flags'] == ['Work permit']
    assert job(description='React, Python. Visa sponsorship offered.')['flags'] == ['Visa or relocation help']
    assert job(seniority_level='Mid-Senior level')['fit'] == 'Check'
    assert job(description='We express interest in spring.')['fit'] == 'Check'
    assert not wanted_title('Stage Développeur Python') and wanted_title('Développeur React')


class Fake:
    name = 'fake'

    def __init__(self, answers):
        self.answers = list(answers)

    def fetch(self, url, name=""):
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_enrich_saves_each_result_and_stops(tmp_path: Path):
    path = tmp_path / 'e.jsonl'
    todo = [(f'https://www.linkedin.com/in/p{i}', f'P{i}', 'test') for i in range(5)]
    answers = [{'company': 'Acme', 'position': 'HR'}, Missing(), Refused(), Refused(), {'company': 'never'}]
    assert run(Fake(answers), todo, path, gap=0, stop_after=2, say=lambda *_: None) == (1, 1)
    assert len(store.load(path)) == 2  # refused profiles are not marked as done


def test_enrich_stops_when_allowance_ends(tmp_path: Path):
    todo = [('https://www.linkedin.com/in/a', 'A', 't'), ('https://www.linkedin.com/in/b', 'B', 't')]
    assert run(Fake([Exhausted('402')]), todo, tmp_path / 'e.jsonl', 0, 2, say=lambda *_: None) == (0, 0)


def test_templates_are_short():
    for key, text in load().items():
        assert key.split('|')[1] in LANGUAGES
        assert len(text.split()) < 75, f'{key} has {len(text.split())} words'


def test_chocodata_response(monkeypatch):
    import io
    import json
    import urllib.request

    from outreach.enrich.providers import ChocoData

    body = {'headline': 'Recruiter', 'current_company': 'Acme', 'location': 'Paris',
            'experience': [{'title': 'Talent Lead', 'company': 'Old Co'}]}
    monkeypatch.setenv('CHOCODATA_API_KEY', 'test')
    monkeypatch.setattr(urllib.request, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(body).encode()))
    found = ChocoData().fetch('https://www.linkedin.com/in/jane')
    assert (found['company'], found['position']) == ('Acme', 'Talent Lead')


def test_search_result_heading():
    found = from_search_result('Jane Doe - Talent Acquisition - Acme | LinkedIn', '')
    assert (found['position'], found['company']) == ('Talent Acquisition', 'Acme')
    assert from_search_result('Jane Doe | LinkedIn', '')['position'] == ''


def test_search_result_for_another_profile_is_rejected(monkeypatch):
    monkeypatch.setenv('TAVILY_API_KEY', 'k')
    body = json.dumps({'results': [{'url': 'https://www.linkedin.com/in/jane-other', 'title': 'Jane - CTO - Acme',
                                    'content': ''}]}).encode()
    monkeypatch.setattr('urllib.request.urlopen', lambda *a, **k: io.BytesIO(body))
    with pytest.raises(Missing):
        Tavily().fetch('https://www.linkedin.com/in/jane', 'Jane Doe')


def test_closed_posting_is_not_listed_as_good():
    assert job_row({'fit': 'Good', 'open': False, 'title': 'Developer'}, 'saved', '')['fit'] == 'Closed'
    assert job_row({'fit': 'Good', 'title': 'Developer'}, 'search', '')['fit'] == 'Good'
    assert job_row({'title': 'Developer'}, 'saved', '')['fit'] == 'Saved'


def test_closed_job_message_needs_a_developer_title():
    person = {'company': 'Acme', 'segment': 'Recruiter', 'role': 'Tech recruiter', 'group_priority': 'A', 'name': 'J',
              'status': 'To contact', 'position': 'Recruiter', 'key': 'in/j', 'base_type': 'Recruiter', 'job': ''}
    data = {'jobs': [], 'applications': [], 'endorsers': {},
            'saved_jobs': [{'company': 'Acme', 'open': False, 'title': 'Payroll Consultant', 'url': 'u'}]}
    assign_reasons([person], data)
    assert person['base_type'] == 'Recruiter'
    data['saved_jobs'][0]['title'] = 'Java Developer'
    assign_reasons([person], data)
    assert person['base_type'] == 'Closed job'
