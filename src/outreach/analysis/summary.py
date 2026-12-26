"""Facts that only change when you load a new export."""
import datetime as dt
from collections import Counter

from .. import config
from ..ingest.export import url_key
from .conversations import when


def facts(data):
    df, convs = data['connections'], data['conversations']
    keys = {url_key(u) for u in df['URL'] if u}
    out = [i for i in data['invitations'] if i['Direction'] == 'OUTGOING']
    accepted = sum(url_key(i['inviteeProfileUrl']) in keys for i in out)
    rows = [('Export date', data['export_date'].isoformat()), ('Connections', len(df)),
            ('New since the old tracker', data['stats']['new']), ('Invitations sent', len(out))]
    if out:
        rows.append(('Invitations accepted', f'{accepted} ({100 * accepted // len(out)}%)'))
    return rows


def pacing(data):
    """Busiest hour per day, to show when you sent fast."""
    me_times = sorted(when(m) for c in data['conversations'] for m in c.mine
                      if when(m).date() >= config.CAMPAIGN_START)
    out = []
    for day, count in sorted(Counter(t.date() for t in me_times).items()):
        if count < 15:
            continue
        times = [t for t in me_times if t.date() == day]
        peak = max(sum(dt.timedelta() <= x - s < dt.timedelta(hours=1) for x in times) for s in times)
        out.append((day.isoformat(), count, peak))
    return out


def weekly(data):
    """(week starting, first messages sent, of which got a reply)."""
    sent, replied = Counter(), Counter()
    for c in data['conversations']:
        if c.started_by_me and c.started >= config.CAMPAIGN_START:
            week = c.started - dt.timedelta(days=c.started.weekday())
            sent[week] += 1
            replied[week] += c.replied
    return [(w.isoformat(), sent[w], replied[w]) for w in sorted(sent)]
