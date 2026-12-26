"""Clean names and emails."""
import re
import unicodedata
import pandas as pd
from ..ingest.connections_csv import read_linkedin_csv


def fix_text(s):
    s = unicodedata.normalize('NFC', s)
    s = s.replace(' ', ' ').replace('​', '').replace('️', '')
    return re.sub(r'\s+', ' ', s).strip()


EMOJI = re.compile(
    '[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF'
    '←-⇿⌀-⏿⬀-⯿‍⃣™®©♀♂]+')


# credentials / suffixes people append to their name on LinkedIn
CRED = (r'(?:ph\.?\s?d\.?|dr\.?|prof\.?|mba|emba|e\.?m\.?b\.?a|mini-mba|msc|m\.sc\.?a?\.?|mfin|cfa|cpa|pmp|safe|csm|cspo|'
        r'acc|actc|pcc|md|mbbs|d\.litt|ing\.?|eng\.?|cswe|csmp|m\.ismi|asc|c\.dir|nacd\.dc|edba|post-mba|executive phd|'
        r'cia|cisa|cissp|frm|acca|shrm-cp|phr|itil|ceng|bsc|ma|llm|jd|rn|mcc|she/her|he/him|they/them)')


PARTICLES_LOWER = ('de', 'du', 'des', 'la', 'le', 'van', 'von', 'der', 'den', 'da', 'di')


PARTICLES_TITLE = ('el', 'al', 'ben', 'bin', 'ait')


def _title_word(w):
    return '-'.join(p[:1].upper() + p[1:].lower() if p else p for p in w.split('-'))


def clean_name(s):
    s = fix_text(s)
    s = EMOJI.sub('', s)
    s = re.sub(r'\([^)]*\)', '', s)                     # (She/Her), (MBA), (nickname)
    s = re.sub(r'[®™©]', '', s)
    s = re.sub(r'^(?:prof\.?\s*)?(?:dr\.?\s+)', '', s, flags=re.I)   # leading Dr / Prof
    s = re.sub(r'^prof\.?\s*dr\.?\s*', '', s, flags=re.I)
    s = re.split(r'\s*,', s)[0]                          # "Name, MBA, PhD" -> "Name"
    for _ in range(4):                                   # "Name PMP" -> "Name"
        s = re.sub(r'\s+' + CRED + r'$', '', s, flags=re.I)
    s = re.sub(r'[|•·~*_"]+', ' ', s)
    s = re.sub(r'[^\w\s\-\'’\.]', '', s)
    s = re.sub(r'\s+', ' ', s).strip(" -.'")
    # Fix ALL CAPS / all lowercase; leave mixed case alone (McDonald, de la Fontaine)
    if s and (s.isupper() or s.islower()):
        parts = []
        for w in s.split(' '):
            lw = w.lower()
            if parts and lw in PARTICLES_LOWER:
                parts.append(lw)
            elif parts and lw in PARTICLES_TITLE:
                parts.append(_title_word(w))
            else:
                parts.append(_title_word(w))
        s = ' '.join(parts)
        s = re.sub(r"\b(D|L)'(\w)", lambda m: m.group(1) + "'" + m.group(2).upper(), s)
    return s


EMAIL_RE = re.compile(r'^[a-z0-9._%+\-]+@[a-z0-9\-]+(\.[a-z0-9\-]+)*\.[a-z]{2,}$')


def clean_email(e):
    e = e.strip().strip('<>;,.').replace(' ', '').lower().replace('mailto:', '')
    return e if EMAIL_RE.match(e) else ''


def clean(src):
    df = src.copy() if isinstance(src, pd.DataFrame) else read_linkedin_csv(src)
    raw_n = len(df)
    for c in ['Company', 'Position', 'Email Address']:  # newer exports omit these
        if c not in df:
            df[c] = ''

    for c in ['First Name', 'Last Name', 'Company', 'Position', 'URL', 'Email Address']:
        df[c] = df[c].map(fix_text)
    df['Position'] = df['Position'].str.replace(r'\bCE0\b', 'CEO', regex=True)

    df['First Name (clean)'] = df['First Name'].map(clean_name)
    df['Last Name (clean)'] = df['Last Name'].map(clean_name)

    # Whole name typed in First Name and only credentials in Last Name ("Jane Doe," | "CFA, Eng")
    cred_only = r'(?i)(' + CRED + r'[\s.]*)+'
    mask = (df['Last Name (clean)'].str.fullmatch(cred_only) | (df['Last Name (clean)'] == '')) \
        & df['First Name (clean)'].str.contains(' ')
    df.loc[mask, 'Last Name (clean)'] = df.loc[mask, 'First Name (clean)'].str.split(' ', n=1).str[1]
    df.loc[mask, 'First Name (clean)'] = df.loc[mask, 'First Name (clean)'].str.split(' ', n=1).str[0]
    df.loc[df['Last Name (clean)'].str.fullmatch(cred_only), 'Last Name (clean)'] = ''

    df['Full Name'] = (df['First Name (clean)'] + ' ' + df['Last Name (clean)']).str.strip()
    df['Email'] = df['Email Address'].map(clean_email)

    # Drop completely empty rows (deleted / hidden accounts) and duplicates
    empty = (df['URL'] == '') & (df['Full Name'] == '')
    removed = int(empty.sum())
    df = df[~empty].copy()
    df = df.drop_duplicates(subset=['URL'])
    df['Connected On'] = pd.to_datetime(df['Connected On'], format='%d %b %Y', errors='coerce')

    stats = dict(
        raw=raw_n, removed_empty=removed, kept=len(df),
        names_changed=int(((df['First Name'] != df['First Name (clean)']) |
                           (df['Last Name'] != df['Last Name (clean)'])).sum()),
        emails=int((df['Email'] != '').sum()),
        emails_fixed=int(((df['Email'] != '') & (df['Email'] != df['Email Address'])).sum()),
        emails_invalid=int(((df['Email Address'] != '') & (df['Email'] == '')).sum()),
    )
    return df, stats
