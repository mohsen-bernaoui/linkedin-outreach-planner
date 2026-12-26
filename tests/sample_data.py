"""A made-up export and postings, for trying the app and for the browser tests. No real person is in it.

    python tests/sample_data.py FOLDER

FOLDER gets a first export under data/exports/, postings, and next/<newer export>.zip to upload in the app.
"""
import csv
import datetime as dt
import json
import sys
import zipfile
from pathlib import Path

ME = 'https://www.linkedin.com/in/me'
TODAY = dt.date.today()

FIRST = ('Amira', 'Bruno', 'Chloé', 'Dario', 'Élodie', 'Farid', 'Gwen', 'Hugo', 'Inès', 'Jonas', 'Karim', 'Lina',
         'Mehdi', 'Nora', 'Omar', 'Paula', 'Rami', 'Sofia', 'Théo', 'Yasmine')
LAST = ('Sample', 'Testperson', 'Demo')
ROLES = ('Technical Recruiter', 'HR Manager', 'CTO', 'Engineering Manager', 'Software Engineer', 'Founder & CEO',
         'Product Manager', 'AI Engineer', 'Talent Acquisition Specialist', 'Computer Science Student', '')
COMPANIES = ('Acme', 'Globex', 'Initech', 'Umbrella Studio', 'Northwind Traders', 'Contoso', '')
LONG = ('Maximiliana-Alexandrine', 'Vandersteenhoven-Oyelaran de la Fontaine',
        'Senior Principal Talent Acquisition and Employer Branding Partner for Europe, the Middle East and Africa',
        'The International Company of Exceptionally Long Legal Names and Holdings SARL')


def people():
    out = [(FIRST[i % len(FIRST)], LAST[i // len(FIRST) % len(LAST)], ROLES[i % len(ROLES)],
            COMPANIES[i % len(COMPANIES)]) for i in range(len(FIRST) * len(LAST))]
    return [*out, LONG, ('ياسمين', 'Testperson', 'Recruiter', 'Acme')]


def url(index):
    return f'https://www.linkedin.com/in/sample-{index}'


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def write(root):
    folder = root / 'data' / 'exports' / f'{TODAY:%m-%d-%Y}'
    everyone = people()
    write_csv(folder / 'Connections.csv',
              ['First Name', 'Last Name', 'URL', 'Email Address', 'Company', 'Position', 'Connected On'],
              [(f, l, url(i), '', c, p, f'{TODAY - dt.timedelta(days=i % 40):%d %b %Y}')
               for i, (f, l, p, c) in enumerate(everyone)])

    messages = []

    def message(thread, index, days_ago, text, theirs=False):
        name = f'{everyone[index][0]} {everyone[index][1]}'
        at = f'{dt.datetime.combine(TODAY - dt.timedelta(days=days_ago), dt.time(10 + theirs)):%Y-%m-%d %H:%M:%S} UTC'
        who = (name, url(index), 'Me', ME) if theirs else ('Me', ME, name, url(index))
        messages.append((thread, *who, at, text, 'INBOX'))

    for index in range(1, 7):                      # written to, no answer: follow-ups
        message(f'quiet-{index}', index, 6, 'Hello, are you hiring developers?')
    for index, answer in ((12, 'Please send your CV'), (13, 'We are not hiring right now, sorry.')):
        message(f'answered-{index}', index, 3, 'Hello, are you hiring developers?')
        message(f'answered-{index}', index, 2, answer, theirs=True)
    write_csv(folder / 'messages.csv', ['CONVERSATION ID', 'FROM', 'SENDER PROFILE URL', 'TO',
                                        'RECIPIENT PROFILE URLS', 'DATE', 'CONTENT', 'FOLDER'], messages)

    write_csv(folder / 'Job Applications.csv',
              ['Application Date', 'Company Name', 'Job Title', 'Job Url', 'Resume Name'],
              [(f'{TODAY - dt.timedelta(days=20):%Y-%m-%d} 09:00:00', 'Globex', 'Java Developer',
                'https://www.linkedin.com/jobs/view/100000001', 'Sample_resume.pdf')])

    postings = [{'job_id': str(200000000 + n), 'url': f'https://www.linkedin.com/jobs/view/{200000000 + n}',
                 'title': title, 'company': company, 'location': place, 'fit': fit, 'flags': flags, 'other_skills': [],
                 'skills': ['React', 'Node.js', 'PostgreSQL'], 'posted_date': str(TODAY - dt.timedelta(days=n)),
                 'seniority_level': 'Entry level', 'poster_name': '', 'poster_url': '', 'is_open': True}
                for n, (title, company, place, fit, flags) in enumerate([
                    ('Full Stack Developer', 'Acme', 'Lyon, France', 'Good', []),
                    ('AI Engineer', 'Initech', 'Remote', 'Check', ['asks for 3 years']),
                    ('React Developer', 'Contoso', 'Paris, France', 'Skip', ['German required'])], 1)]
    (root / 'output').mkdir(parents=True, exist_ok=True)
    (root / 'output' / 'jobs.json').write_text(json.dumps(postings), encoding='utf-8')
    write_next(folder, root / 'next')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
    from make_sample_data import resume_content
    resume_content(root / 'data' / 'resumes' / 'resume_content.toml')


def write_next(folder, out):
    """The same export a day later: one person changed job and one is new."""
    with open(folder / 'Connections.csv', encoding='utf-8', newline='') as f:
        header, *rows = csv.reader(f)
    rows[2][4] = 'Contoso Labs'
    rows.append(['Nina', 'Newcomer', url(999), '', 'Acme', 'Technical Recruiter', f'{TODAY:%d %b %Y}'])
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / 'Connections.csv', header, rows)
    with zipfile.ZipFile(out / f'Basic_LinkedInDataExport_{TODAY + dt.timedelta(days=1):%m-%d-%Y}.zip', 'w') as z:
        z.write(out / 'Connections.csv', 'Connections.csv')
        for other in ('messages.csv', 'Job Applications.csv'):
            z.write(folder / other, other)
    (out / 'Connections.csv').unlink()


if __name__ == '__main__':
    write(Path(sys.argv[1]))
