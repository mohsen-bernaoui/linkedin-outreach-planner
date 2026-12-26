"""Read LinkedIn data exports, as folders or as the zips LinkedIn sends. The newest wins."""
import csv
import datetime as dt
import re
import urllib.parse
import zipfile
from pathlib import Path

from .connections_csv import read_linkedin_csv

csv.field_size_limit(10 ** 8)

DATE_IN_NAME = re.compile(r'\d{2}-\d{2}-\d{4}')
NOWHERE = Path('/no-such-export-file')


def url_key(url):
    """Comparable form of a profile URL (first one of a comma list)."""
    u = urllib.parse.unquote((url or '').split(',')[0].strip()).lower().split('?')[0].rstrip('/')
    return 'in/' + u.split('/in/', 1)[1].split('/')[0] if '/in/' in u else u


class Source:
    """One export: a folder, or a zip."""

    def __init__(self, path):
        self.path, self.name = path, path.name
        found = DATE_IN_NAME.search(path.name)
        self.date = (dt.datetime.strptime(found.group(), '%m-%d-%Y').date() if found
                     else dt.date.fromtimestamp(path.stat().st_mtime))
        if path.is_dir():
            self.files = {p.name: p for p in sorted(path.rglob('*.csv'))}
        else:
            archive = zipfile.ZipFile(path)
            self.files = {n.rsplit('/', 1)[-1]: zipfile.Path(archive, n)
                          for n in sorted(archive.namelist()) if n.lower().endswith('.csv')}


class Export:
    """All exports seen as one: each file comes from the newest export that has it."""

    def __init__(self, sources):
        self.sources = sorted(sources, key=lambda s: (s.date, 'Connections.csv' in s.files), reverse=True)
        current = next((s for s in self.sources if 'Connections.csv' in s.files), None)
        if not current:
            raise SystemExit('No export with a Connections.csv. Put the LinkedIn zip in data/inbox/.')
        self.name, self.date = current.name, current.date

    def every(self, filename):
        """[(source, file)] newest first."""
        return [(s, s.files[filename]) for s in self.sources if filename in s.files]

    def filenames(self):
        return sorted({name for s in self.sources for name in s.files})

    def __truediv__(self, filename):
        found = self.every(filename)
        return found[0][1] if found else NOWHERE


def latest_export(*roots):
    sources = []
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.iterdir()):
            if path.is_dir() or (path.suffix.lower() == '.zip' and zipfile.is_zipfile(path)):
                source = Source(path)
                if source.files:
                    sources.append(source)
    return Export(sources)


def export_date(folder):
    return folder.date


def connections(folder):
    return read_linkedin_csv(folder / 'Connections.csv')


def older_details(folder):
    """url -> Company/Position/Email from any export, newest non-empty value first."""
    out = {}
    for source, path in folder.every('Connections.csv'):
        for row in read_linkedin_csv(path).to_dict('records'):
            key = url_key(row.get('URL'))
            if not key:
                continue
            known = out.setdefault(key, {})
            for column in ('Company', 'Position', 'Email Address'):
                if row.get(column, '').strip() and column not in known:
                    known[column] = row[column].strip()
                    if column == 'Position':
                        known['source'] = f'export {source.date:%d %b %Y}'
    return out


def _rows(path):
    if not path.exists():
        return []
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def messages(folder):
    return _rows(folder / 'messages.csv')


def invitations(folder):
    return _rows(folder / 'Invitations.csv')
