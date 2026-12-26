"""Turn the content file into a flat list of (kind, value) blocks, shared by the PDF and Word writers.

Order is the reading order an applicant tracking system sees. Kinds: name, title, contact, heading,
text, lead (bold start, rest), role, bullet, rule, subject.
"""

HEADINGS = {
    'EN': {'summary': 'PROFESSIONAL SUMMARY', 'skills': 'CORE SKILLS', 'experience': 'PROFESSIONAL EXPERIENCE',
           'projects': 'PROJECTS', 'education': 'EDUCATION', 'activities': 'ACTIVITIES & LANGUAGES'},
    'FR': {'summary': 'PROFIL PROFESSIONNEL', 'skills': 'COMPÉTENCES TECHNIQUES',
           'experience': 'EXPÉRIENCE PROFESSIONNELLE', 'projects': 'PROJETS', 'education': 'FORMATION',
           'activities': 'ACTIVITÉS ET LANGUES'},
}
MONTHS = {
    'EN': ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
           'November', 'December'),
    'FR': ('janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
           'novembre', 'décembre'),
}


def head(book, title, contact):
    h = book['header']
    return [('name', h['name']), ('title', title), ('contact', h[contact]), ('contact', h['links'])]


def resume(book, track, code):
    page, names = book[track][code], HEADINGS[code]
    out = head(book, page['title'], f'contact_{code}')
    out += [('heading', names['summary']), ('text', page['summary']), ('heading', names['skills'])]
    colon = ' :' if code == 'FR' else ':'
    out += [('lead', (label + colon, ' ' + text)) for label, text in page['skills']]
    for section in ('experience', 'projects'):
        out.append(('heading', names[section]))
        for item in page[section]:
            out.append(('role', ' | '.join(x for x in (item['title'], item.get('org'), item['dates']) if x)))
            out += [('bullet', b) for b in item['bullets']]
    for section in ('education', 'activities'):
        out.append(('heading', names[section]))
        out += [('lead', (start, rest)) for start, rest in book[section][code]]
    return out


def letter(book, track, code, today):
    words = book['letters']
    out = head(book, book[track][code]['title'], f'letter_contact_{code}') + [('rule', '')]
    out.append(('text', f'{today.day} {MONTHS[code][today.month - 1]} {today.year}'))
    for part in ('recipient', 'subject', 'salutation', 'opening', track, 'strengths', 'closing', 'thanks', 'signoff'):
        text = words[track][code] if part == track else words[f'{code}_{part}']
        out.append(('subject' if part == 'subject' else 'text', text))
    return out


def offer(book, code):
    page = book['offer'][code]
    out = head(book, page['title'], f'letter_contact_{code}') + [('rule', '')]
    for heading, text in page['sections']:
        out += [('heading', heading.upper()), ('text', text)]
    return out
