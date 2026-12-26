"""Write a made-up LinkedIn export and resume content, so the tool can be tried without your own data.

    python examples/make_sample_data.py [data folder]
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

PEOPLE = [  # first name, last name, company, position
    ('Ava', 'Martin', 'Northwind Software', 'Technical Recruiter'),
    ('Liam', 'Keller', 'Northwind Software', 'Head of Engineering'),
    ('Noor', 'Haddad', 'Contoso Digital', 'Senior Full Stack Developer'),
    ('Jonas', 'Weber', 'Fabrikam Labs', 'Founder & CEO'),
    ('Ines', 'Moreau', 'Talent Bridge Recruitment', 'Consultant'),
    ('Omar', 'Said', 'Tailspin Data', 'Data Scientist'),
    ('Sofia', 'Rossi', 'Adventure Works', 'HR Manager'),
    ('Marc', 'Dubois', 'Lycée Example', 'Étudiant'),
]
ME = 'https://www.linkedin.com/in/sample-user'


def profile(first, last):
    return f'https://www.linkedin.com/in/sample-{first}-{last}'.lower()


def write_csv(path, rows, preamble=''):
    with path.open('w', encoding='utf-8', newline='') as f:
        f.write(preamble)
        csv.writer(f).writerows(rows)


def export(folder):
    folder.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    rows = [['First Name', 'Last Name', 'URL', 'Email Address', 'Company', 'Position', 'Connected On']]
    rows += [[first, last, profile(first, last), '', company, position,
              (today - dt.timedelta(days=20 + 30 * i)).strftime('%d %b %Y')]
             for i, (first, last, company, position) in enumerate(PEOPLE)]
    write_csv(folder / 'Connections.csv', rows, 'Notes:\n"A made-up export."\n\n')

    def message(cid, sender, to, name, to_name, days_ago, text):
        sent = dt.datetime.combine(today - dt.timedelta(days=days_ago), dt.time(10, 0))
        return [cid, sender, to, to_name, name, f'{sent:%Y-%m-%d %H:%M:%S} UTC', text]

    ava, noor = profile('Ava', 'Martin'), profile('Noor', 'Haddad')
    write_csv(folder / 'messages.csv', [
        ['CONVERSATION ID', 'SENDER PROFILE URL', 'RECIPIENT PROFILE URLS', 'TO', 'FROM', 'DATE', 'CONTENT'],
        message('c1', ME, ava, 'Sample User', 'Ava Martin', 9, 'Hi Ava, are you recruiting developers?'),
        message('c1', ava, ME, 'Ava Martin', 'Sample User', 8, 'Please apply on our website.'),
        message('c2', ME, noor, 'Sample User', 'Noor Haddad', 6, 'Hi Noor, is your team hiring?'),
    ])


def resume_content(path):
    """One table per track and language, the shape `resumes` expects."""
    def value(item):
        return json.dumps(item, ensure_ascii=False)   # JSON strings and lists are valid TOML

    lines = ['[header]', 'name = "Sample User"', 'links = "github.com/example"']
    for language in ('EN', 'FR'):
        lines += [f'contact_{language} = "City | user@example.com"', f'letter_contact_{language} = "user@example.com"']
    for track in ('AI', 'FullStack', 'Java'):
        for language in ('EN', 'FR'):
            lines += ['', f'[{track}.{language}]', f'title = {value(track + " developer")}',
                      'summary = "Two or three sentences about you."',
                      f'skills = {value([["Languages", "Java, Python, TypeScript"], ["Tools", "Docker, Git"]])}']
            for section in ('experience', 'projects'):
                lines += [f'[[{track}.{language}.{section}]]', 'title = "A role or project"', 'org = "Somewhere"',
                          'dates = "2025"', 'bullets = ["What you built.", "What changed because of it."]']
    for section, text in (('education', 'A degree'), ('activities', 'Languages spoken')):
        lines += ['', f'[{section}]']
        lines += [f'{language} = {value([[text + ": ", "details"]])}' for language in ('EN', 'FR')]
    lines += ['', '[letters]']
    for language in ('EN', 'FR'):
        for part in ('recipient', 'subject', 'salutation', 'opening', 'strengths', 'closing', 'thanks', 'signoff'):
            lines.append(f'{language}_{part} = {value(part.capitalize() + " text.")}')
    for track in ('AI', 'FullStack', 'Java'):
        lines += [f'[letters.{track}]', 'EN = "Why this kind of role."', 'FR = "Pourquoi ce type de poste."']
    for language in ('EN', 'FR'):
        lines += ['', f'[offer.{language}]', 'title = "Freelance offer"',
                  f'sections = {value([["What I do", "Web applications."]])}']
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main(data='data'):
    data = Path(data)
    export(data / 'inbox' / 'sample-export')
    content = data / 'resumes' / 'resume_content.toml'
    if not content.exists():
        resume_content(content)
    print(f'Sample data written under {data}/')


if __name__ == '__main__':
    main(*sys.argv[1:])
