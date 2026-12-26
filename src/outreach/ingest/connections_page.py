"""Titles from a pasted LinkedIn "Connections" page (.txt files in data/inbox)."""
import datetime as dt
import re
import unicodedata
from collections import defaultdict

from .export import url_key

CONNECTED = re.compile(r'^Connected on (\w+ \d{1,2}, \d{4})$')
AT = re.compile(r'(?:\s@\s?|@|\bat\b|\bchez\b)\s*([^|\-–·•,(]+)', re.I)


def name_key(text):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKD', text or '').casefold())


def parse(text):
    """[(name, headline, connected date)]. An entry is: name, headline, 'Connected on ...'."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    out = []
    for i, line in enumerate(lines):
        found = CONNECTED.match(line)
        if not found or i < 2:
            continue
        date = dt.datetime.strptime(found.group(1), '%B %d, %Y').date()
        name, headline = lines[i - 2], lines[i - 1]
        if name.endswith('profile picture'):       # this person has no headline
            name, headline = lines[i - 1], ''
        out.append((name, headline, date))
    return out


def load(*folders):
    """Entries of every pasted file, without repeats; a later file wins."""
    entries = {}
    paths = [path for folder in folders if folder.exists() for path in folder.glob('*.txt')]
    for path in sorted(paths, key=lambda p: p.stat().st_mtime):
        for name, headline, date in parse(path.read_text(encoding='utf-8-sig', errors='replace')):
            entries[(name_key(name), date)] = (name, headline, date)
    return list(entries.values())


def match(entries, people):
    """url_key -> (headline, date). `people` is [(url, name, connected date)].
    Same name and a date within one day, and only when exactly one person fits."""
    by_name = defaultdict(list)
    for url, name, date in people:
        by_name[name_key(name)].append((url_key(url), date))
    out, clashes = {}, set()
    for name, headline, date in entries:
        hits = [key for key, on in by_name.get(name_key(name), []) if on and abs((on - date).days) <= 1]
        if len(hits) != 1:
            continue
        if hits[0] in out:
            clashes.add(hits[0])
        out[hits[0]] = (headline, date)
    for key in clashes:
        del out[key]
    return out


def company_from(headline, known):
    """Company named in a headline: after at/chez/@, else a part that is a company you already know."""
    found = AT.search(headline or '')
    if found:
        return found.group(1).strip(' .')
    for part in re.split(r'\s[|\-–·•]\s|[|·•,]', headline or ''):
        key = name_key(part)
        if len(key) > 3 and key in known:
            return known[key]
    return ''
