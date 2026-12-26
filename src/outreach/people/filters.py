"""Filters for the `connections` command."""
import re
import pandas as pd
from .classify import canon
from .rules import ORDER, SHORT


# =============================================================================
# 4. FILTERS
# =============================================================================

def _resolve_groups(names):
    out = []
    for n in names:
        hit = [g for g in ORDER if n.lower() in g.lower() or n.lower() == SHORT[g].lower()]
        if not hit:
            raise SystemExit(f"--group '{n}' matches no group. Groups: " + '; '.join(ORDER))
        out += hit
    return list(dict.fromkeys(out))


def apply_filters(df, a):
    m = pd.Series(True, index=df.index)
    if a.group:
        m &= df['Group'].isin(_resolve_groups(a.group))
    if a.exclude_group:
        m &= ~df['Group'].isin(_resolve_groups(a.exclude_group))
    if a.priority:
        m &= df['Priority'].isin([p.upper() for p in a.priority])
    if a.with_email:
        m &= df['Email'] != ''
    if a.lang:
        m &= df['Language'] == a.lang.upper()
    if a.seniority:
        m &= df['Seniority'].str.lower().str.contains('|'.join(re.escape(s.lower()) for s in a.seniority))
    if a.since:
        m &= df['Connected On'] >= pd.Timestamp(a.since)
    if a.until:
        m &= df['Connected On'] <= pd.Timestamp(a.until)
    text = (df['Position'] + ' | ' + df['Company']).map(canon)
    if a.keyword:
        m &= text.str.contains('|'.join(re.escape(canon(k).strip()) for k in a.keyword))
    if a.exclude:
        m &= ~text.str.contains('|'.join(re.escape(canon(k).strip()) for k in a.exclude))
    if a.status:
        m &= df['Status'].str.lower().isin([s.lower() for s in a.status])
    if a.review:
        m &= df['Confidence'] != 'High'
    out = df[m]
    if a.limit:
        out = out.head(a.limit)
    return out


def filters_used(a):
    return any([a.group, a.exclude_group, a.priority, a.with_email, a.lang, a.seniority, a.since, a.until,
                a.keyword, a.exclude, a.status, a.review, a.limit])


def describe_filters(a):
    parts = []
    for name in ('group', 'exclude_group', 'priority', 'lang', 'seniority', 'since', 'until', 'keyword', 'exclude',
                 'status', 'limit'):
        v = getattr(a, name)
        if v:
            parts.append(f"{name.replace('_', '-')}={','.join(v) if isinstance(v, list) else v}")
    if a.with_email:
        parts.append('with-email')
    if a.review:
        parts.append('review')
    return ' · '.join(parts)
