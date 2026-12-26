"""Every CSV of your exports as plain tables."""
import csv
import io
import re
from collections import namedtuple

Table = namedtuple('Table', 'name source date header rows')


def _parse(path):
    with path.open('r', encoding='utf-8-sig', errors='replace', newline='') as f:
        text = f.read()
    lines = list(csv.reader(io.StringIO(text)))
    # Connections.csv opens with a "Notes:" paragraph before its header
    start = next((i for i, row in enumerate(lines[:6]) if row[:2] == ['First Name', 'Last Name']), 0)
    lines = [row for row in lines[start:] if any(cell.strip() for cell in row)]
    return (lines[0], lines[1:]) if lines else ([], [])


def tables(folder):
    """One table per file name. Numbered parts of one list (Job Applications_1.csv) are joined."""
    grouped = {}
    for filename in folder.filenames():
        grouped.setdefault(re.sub(r'_\d+(?=\.csv$)', '', filename), []).append(filename)
    out = []
    for name, parts in sorted(grouped.items(), key=lambda kv: kv[0].lower()):
        header, rows, source = [], [], None
        for part in parts:
            latest, path = folder.every(part)[0]
            if source and latest is not source:      # a part left over from an older export
                continue
            head, body = _parse(path)
            source, header = latest, header or head
            rows += body
        out.append(Table(name[:-4], source.name, source.date, header, rows))
    return out
