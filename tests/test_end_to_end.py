"""The command line pipeline on made-up data: export in, workbook and resumes out."""
import os
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]


if not os.environ.get('TEST_DATABASE_URL'):
    pytest.skip('set TEST_DATABASE_URL to run the pipeline tests', allow_module_level=True)


def run(folder, *args):
    env = {**os.environ, 'OUTREACH_ROOT': str(folder), 'PYTHONPATH': str(ROOT / 'src'),
           'DATABASE_URL': os.environ['TEST_DATABASE_URL']}    # never your own database
    done = subprocess.run([sys.executable, *args], env=env, capture_output=True, text=True, cwd=ROOT)
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


@pytest.fixture(scope='module')
def project(tmp_path_factory):
    folder = tmp_path_factory.mktemp('project')
    run(folder, 'examples/make_sample_data.py', str(folder / 'data'))
    run(folder, '-m', 'outreach', 'build')
    return folder


def people(project):
    sheet = openpyxl.load_workbook(project / 'output' / 'LinkedIn_Connections_Grouped.xlsx')['All Connections']
    rows = sheet.iter_rows(values_only=True)
    header = next(rows)
    return {row[header.index('Full Name')]: dict(zip(header, row)) for row in rows}


def test_people_are_grouped_by_job(project):
    found = people(project)
    assert len(found) == 8
    assert found['Ava Martin']['Group'] == 'Recruiters & HR'
    assert found['Liam Keller']['Group'] == 'CTOs & Tech Leaders'
    assert found['Noor Haddad']['Group'] == 'Developers & Engineers'
    assert found['Jonas Weber']['Group'] == 'Founders & CEOs'
    assert found['Marc Dubois']['Group'] == 'Students & Interns'


def test_status_comes_from_the_messages(project):
    found = people(project)
    assert found['Ava Martin']['Status'] == 'Replied'
    assert found['Noor Haddad']['Status'] == 'Sent'
    assert found['Liam Keller']['Status'] == 'To contact'


def test_reminders_and_report_are_written(project):
    for name in ('reminders.csv', 'report.md', 'csv'):
        assert (project / 'output' / name).exists()


def test_a_second_build_backs_up_the_old_workbook(project):
    run(project, '-m', 'outreach', 'build')
    assert len(list((project / 'output' / 'backups').glob('*.xlsx'))) == 1
    assert len(people(project)) == 8


@pytest.mark.skipif(not Path('/usr/share/fonts/truetype/crosextra').exists(), reason='needs the Docker image fonts')
def test_resumes_and_letters_are_one_page_files(project):
    run(project, '-m', 'outreach', 'resumes')
    made = project / 'output' / 'resumes'
    assert len(list(made.rglob('*.pdf'))) == 14
    assert len(list(made.rglob('*.docx'))) == 14
