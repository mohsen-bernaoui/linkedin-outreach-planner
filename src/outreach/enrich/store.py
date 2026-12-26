"""One JSON line per fetched profile, appended as it arrives."""
import json

from ..ingest.export import url_key


def load(path):
    """url -> everything learned about that profile. A later empty answer never erases an earlier one."""
    out = {}
    if path.exists():
        with open(path, encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                row = json.loads(line)
                known = out.setdefault(url_key(row['url']), {'tried': {}})
                gained = row.get('position') or row.get('company')
                if row.get('source'):
                    known['tried'][row['source']] = row.get('fetched_on', '')
                keep = {k: v for k, v in row.items() if v not in ('', None, [])}
                if not gained:      # keep the name of whoever actually found something
                    keep.pop('source', None)
                    keep.pop('fetched_on', None)
                keep['ok'] = bool(row.get('ok') or known.get('ok'))
                known.update(keep)
    return out


def append(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
