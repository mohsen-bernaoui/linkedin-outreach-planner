"""Group, seniority, language and priority of a connection."""
import re
import unicodedata
import pandas as pd
from .rules import CONFLICTS, FR_CO, FR_WORDS, ORDER, RECRUIT_CO, TECH_CO, TECH_RECRUIT, WHY, _RULES, _SEN, _SYN


# =============================================================================
# 2. GROUPING + PRIORITY
# =============================================================================
#
# How a job title is classified:
#   1. norm()      lowercase, strip accents, collapse "C.E.O" -> "ceo"
#   2. SYNONYMS    rewrite tricky phrases into one canonical word, so that e.g.
#                  "Business Development" is not read as a developer, "Vice
#                  President" is not read as a founder, and "Directrice" is
#                  read like "Directeur"
#   3. RULES       the first group whose keywords match wins (order = precedence)
#   4. company     anyone at a recruitment agency counts as a recruiter
#
# Every row also gets: the keyword that decided it ("Matched on"), the other
# groups the title also fits ("Also fits"), a confidence label, a seniority
# level and a guessed message language.

def norm(s):
    """lowercase, strip accents, pad with spaces so ' ceo ' style patterns work."""
    s = unicodedata.normalize('NFKD', s.lower())
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r'\b([a-z])\.(?=[a-z]\b\.?)', r'\1', s)     # c.e.o / d.g. -> ceo / dg
    s = re.sub(r'\b([a-z]{1,3})\.(\s|$)', r'\1 ', s)        # trailing dot of an acronym
    return ' ' + re.sub(r'[^a-z0-9&+/#]+', ' ', s) + ' '


def canon(s):
    t = norm(s)
    for p, r in _SYN:
        t = p.sub(r, t)
    return ' ' + re.sub(r'\s+', ' ', t).strip() + ' '


def _match(t, pats):
    for p in pats:
        m = p.search(t)
        if m:
            return m.group(0).strip()
    return None


def any_(t, pats):
    return any(re.search(p, t) for p in pats)


def classify_row(pos, co):
    """Return group, matched keyword, other groups that fit, confidence."""
    t = canon(pos)
    c = canon(co)
    if t.strip() == '':
        if any_(c, RECRUIT_CO):
            return 'Recruiters & HR', 'company: recruitment agency', '', 'Medium'
        return 'Unclassified (no title)', '', '', 'Low'
    hits = []
    for g, pats in _RULES:
        k = _match(t, pats)
        if k:
            hits.append((g, k))
    if not hits:
        group, kw, also = 'Other Professionals', '', []
    else:
        group, kw = hits[0]
        also = [g for g, _ in hits[1:]]
    if group in ('Consultants & Freelancers', 'Executives & Directors', 'Other Professionals',
                 'Marketing, Sales & BizDev', 'Product, Design & Project') and any_(c, RECRUIT_CO):
        also = [group] + also if group != 'Other Professionals' else also
        group, kw = 'Recruiters & HR', 'company: recruitment agency'
    if group == 'Other Professionals':
        conf = 'Low'
    elif kw == 'company: recruitment agency' or set(also) & CONFLICTS.get(group, set()):
        conf = 'Medium'
    else:
        conf = 'High'
    return group, kw, ', '.join(dict.fromkeys(a for a in also if a != group)), conf


def classify(pos, co):
    return classify_row(pos, co)[0]


def seniority(pos):
    t = canon(pos)
    if not t.strip():
        return ''
    for lvl, pats in _SEN:
        if _match(t, pats):
            return lvl
    return 'Mid / Unspecified'


def language(pos, co):
    """Guess which language to write in: FR if the title or company is French."""
    raw = pos + ' ' + co
    if re.search(r'[éèêàçùûôîï]', raw.lower()) or FR_WORDS.search(canon(pos)) or FR_CO.search(norm(co)):
        return 'FR'
    if not pos.strip() and not co.strip():
        return ''
    return 'EN'


def priority(group, pos, co):
    """A = contact first, B = worth a message, C = low relevance for a dev job / freelance search."""
    p, c = canon(pos), canon(co)
    tech = any_(c, TECH_CO) or any_(p, TECH_CO)
    if group == 'Recruiters & HR':
        return 'A' if (any_(p, TECH_RECRUIT) or any_(c, TECH_CO)) else 'B'
    if group == 'CTOs & Tech Leaders':
        return 'A'
    if group == 'Founders & CEOs':
        return 'A' if tech else 'B'
    if group == 'Developers & Engineers':
        return 'A' if any_(p, [r'java', r'spring', r'angular', r'full ?-?stack', r'back ?-?end',
                               r'senior', r'lead', r'staff', r'principal']) else 'B'
    if group in ('Executives & Directors', 'Product, Design & Project', 'Consultants & Freelancers'):
        return 'B' if tech else 'C'
    if group == 'Marketing, Sales & BizDev':
        # agencies subcontract web work; sales people at tech/IT-services firms know who is hiring
        return 'B' if (any_(c, [r'agence', r'agency', r'digital', r'web', r'studio', r'marketing']) or any_(c, TECH_CO)) else 'C'
    return 'C'


def group_all(df):
    res = [classify_row(p, c) for p, c in zip(df['Position'], df['Company'])]
    df['Group'] = [r[0] for r in res]
    df['Matched on'] = [r[1] for r in res]
    df['Also fits'] = [r[2] for r in res]
    df['Confidence'] = [r[3] for r in res]
    df['Priority'] = [priority(g, p, c) for g, p, c in zip(df['Group'], df['Position'], df['Company'])]
    df['Seniority'] = df['Position'].map(seniority)
    df['Language'] = [language(p, c) for p, c in zip(df['Position'], df['Company'])]
    df['Why reach out'] = df['Group'].map(WHY)
    df['Auto Group'] = df['Group']
    df['Auto Priority'] = df['Priority']
    for col in ('Status', 'Date Contacted', 'Notes'):
        df[col] = ''
    df['Status'] = 'To contact'
    return sort_rows(df)


def sort_rows(df):
    df['g_ord'] = df['Group'].map(lambda g: ORDER.index(g) if g in ORDER else len(ORDER))
    return df.sort_values(['g_ord', 'Priority', 'Connected On'], ascending=[True, True, False])


# =============================================================================
# 3. CARRY OVER YOUR TRACKING FROM A PREVIOUS RUN  (--previous)
# =============================================================================

def apply_previous(df, path):
    """Copy Status / Date Contacted / Notes from an earlier output, matched on LinkedIn URL.
    If you changed a Group or Priority by hand in that file, your change is kept too."""
    old = pd.read_excel(path, sheet_name='All Connections', dtype=str).fillna('')
    old = old[old['LinkedIn URL'] != ''].drop_duplicates('LinkedIn URL').set_index('LinkedIn URL')
    idx = df['URL'].isin(old.index)
    o = old.reindex(df.loc[idx, 'URL'])
    for col in ('Status', 'Date Contacted', 'Notes'):
        if col in o.columns:
            vals = o[col].values
            df.loc[idx, col] = [v if v != '' else cur for v, cur in zip(vals, df.loc[idx, col])]
    tracked = int(((df.loc[idx, 'Status'] != 'To contact') | (df.loc[idx, 'Notes'] != '') |
                   (df.loc[idx, 'Date Contacted'] != '')).sum())
    kept = 0
    for col, auto in (('Group', 'Auto Group'), ('Priority', 'Auto Priority')):
        if col in o.columns and auto in o.columns:
            edited = (o[col].values != o[auto].values) & (o[col].values != '')
            kept += int(edited.sum())
            df.loc[idx, col] = [n if e else cur for n, e, cur in zip(o[col].values, edited, df.loc[idx, col])]
    df['Why reach out'] = df['Group'].map(WHY).fillna('')
    return sort_rows(df), tracked, kept
