"""`enrich`: add company and title to profiles, a few at a time, saving each one."""
import argparse
import datetime as dt
import time

from .. import config
from ..workbook.build import read_json
from . import store
from .providers import PROVIDERS, Exhausted, Missing, Refused
from .queue import candidates


def run(provider, todo, path, gap, stop_after, say=print):
    """Returns (saved, missing). Stops after `stop_after` refusals in a row or when the allowance ends."""
    saved = missing = refused = 0
    for number, (url, name, reason) in enumerate(todo):
        if number:
            time.sleep(gap)
        row = {'url': url, 'fetched_on': dt.date.today().isoformat(), 'source': provider.name}
        try:
            row.update(provider.fetch(url, name), ok=True)
            saved += 1
            say(f"{number + 1}/{len(todo)} {name}: {row['position'] or '-'} @ {row['company'] or '-'}")
        except Missing:
            row['ok'] = False
            missing += 1
            say(f'{number + 1}/{len(todo)} {name}: no public data')
        except Refused as exc:
            refused += 1
            say(f'{number + 1}/{len(todo)} {name}: refused. {exc}')
            if refused >= stop_after:
                say(f'Stopped after {refused} refusals in a row.')
                break
            continue
        except Exhausted as exc:
            say(str(exc))
            break
        refused = 0
        store.append(path, row)
    return saved, missing


def waiting(provider_name, found):
    from ..service.build import load as load_data

    return candidates(load_data(read_json(config.JOBS)), found, provider_name)


def look_up(provider_name, limit, say=print):
    """One batch with one provider. Returns (saved, missing)."""
    found = store.load(config.ENRICHMENT)
    batch = waiting(provider_name, found)[:limit]
    if not batch:
        return 0, 0
    provider = PROVIDERS[provider_name]()
    return run(provider, batch, config.ENRICHMENT, config.SEARCH_GAP_SECONDS, config.STOP_AFTER_BLOCKS, say)


def main():
    ap = argparse.ArgumentParser(description='Fill in missing company and title through a search API (your own key). No LinkedIn login.')
    ap.add_argument('--provider', choices=list(PROVIDERS), default='tavily')
    ap.add_argument('--limit', type=int, default=20, help='profiles this run (default %(default)s)')
    ap.add_argument('--dry-run', action='store_true', help='list who would be fetched, send nothing')
    args = ap.parse_args()

    todo = waiting(args.provider, store.load(config.ENRICHMENT))
    print(f'{len(todo)} profiles waiting for {args.provider}; taking up to {args.limit} now.')
    if args.dry_run:
        for url, name, reason in todo[:args.limit]:
            print(f'  {name} ({reason}) {url}')
        return
    try:
        saved, missing = look_up(args.provider, args.limit)
    except Exhausted as exc:
        raise SystemExit(str(exc))
    print(f'\nSaved {saved}, without public data {missing}. Next: docker compose run --rm app build')
