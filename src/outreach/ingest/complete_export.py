"""Applications, saved jobs and endorsements (only in LinkedIn's complete export)."""
import datetime as dt
import re

from .export import _rows, url_key

APPLICATION_FILE = re.compile(r'^Job Applications(_\d+)?\.csv$')


def when(text):
    for form in ('%m/%d/%y, %I:%M %p', '%Y-%m-%d %H:%M:%S', '%Y/%m/%d %H:%M:%S UTC', '%d %b %Y'):
        try:
            return dt.datetime.strptime((text or '').strip(), form).date()
        except ValueError:
            pass
    return None


def applications(folder):
    """Newest first."""
    out, seen = [], set()
    for filename in folder.filenames():
        if not APPLICATION_FILE.match(filename):
            continue
        for row in _rows(folder / filename):
            key = (row.get('Job Url'), row.get('Application Date'))
            if key in seen:
                continue
            seen.add(key)
            out.append({'date': when(row.get('Application Date')), 'company': (row.get('Company Name') or '').strip(),
                        'title': (row.get('Job Title') or '').strip(), 'url': row.get('Job Url') or '',
                        'resume': row.get('Resume Name') or ''})
    return sorted(out, key=lambda a: a['date'] or dt.date.min, reverse=True)


def saved_jobs(folder):
    out = []
    for row in _rows(folder / 'Saved Jobs.csv'):
        url = row.get('Job Url') or ''
        found = re.search(r'/jobs/view/(?:[^/?]*?-)?(\d{6,})', url)
        out.append({'job_id': found.group(1) if found else '', 'url': url, 'saved_on': when(row.get('Saved Date')),
                    'title': (row.get('Job Title') or '').strip(), 'company': (row.get('Company Name') or '').strip()})
    return out


def endorsers(folder):
    """url_key -> number of endorsements that person gave you."""
    out = {}
    for row in _rows(folder / 'Endorsement_Received_Info.csv'):
        url = (row.get('Endorser Public Url') or '').strip()
        if url:
            key = url_key(url if '://' in url else 'https://' + url)
            out[key] = out.get(key, 0) + 1
    return out
