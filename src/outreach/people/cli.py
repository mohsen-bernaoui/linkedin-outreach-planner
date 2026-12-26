"""Command line of the `connections` command."""
import argparse
import os
import pandas as pd
from .classify import apply_previous, group_all
from .clean import clean
from .filters import apply_filters, describe_filters, filters_used
from .rules import ORDER
from ..workbook.classic import build_filtered, build_full


# =============================================================================
# MAIN
# =============================================================================

EXAMPLES = """examples:
  # full grouped workbook (same as before, plus the new columns)
  python linkedin_connections.py Connections.csv

  # today's batch: 25 Priority-A recruiters and CTOs not contacted yet, carrying over your tracking
  python linkedin_connections.py Connections.csv --previous LinkedIn_Connections_Grouped.xlsx \\
      --group recruiters cto --priority A --status "To contact" --limit 25

  # French-speaking founders connected since June who have an email
  python linkedin_connections.py Connections.csv --group founders --lang fr --since 2026-06-01 --with-email

  # anyone mentioning Java or Angular, excluding students
  python linkedin_connections.py Connections.csv --keyword java angular --exclude-group students

  # rows the script was unsure about, to check by hand
  python linkedin_connections.py Connections.csv --review
"""


def main():
    ap = argparse.ArgumentParser(description='Clean, group and filter a LinkedIn Connections.csv export.',
                                 epilog=EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('csv', help='path to Connections.csv from your LinkedIn data export')
    ap.add_argument('--out-dir', default='.', help='folder for the output files (default: current folder)')
    ap.add_argument('--previous', metavar='XLSX',
                    help='earlier LinkedIn_Connections_Grouped.xlsx: keeps your Status/Date/Notes and manual Group/Priority edits')

    f = ap.add_argument_group('filters (any combination; writes Filtered_Connections.xlsx/.csv)')
    f.add_argument('--group', nargs='+', metavar='NAME', help='e.g. recruiters cto founders developers (partial names work)')
    f.add_argument('--exclude-group', nargs='+', metavar='NAME', help='groups to leave out, e.g. students other')
    f.add_argument('--priority', nargs='+', choices=list('ABCabc'), help='e.g. A or A B')
    f.add_argument('--with-email', action='store_true', help='only people who share an email')
    f.add_argument('--lang', choices=['fr', 'en', 'FR', 'EN'], help='guessed message language')
    f.add_argument('--seniority', nargs='+', metavar='LEVEL',
                   help='intern, junior, mid, senior, manager, director, executive (partial names work)')
    f.add_argument('--since', metavar='YYYY-MM-DD', help='connected on or after this date')
    f.add_argument('--until', metavar='YYYY-MM-DD', help='connected on or before this date')
    f.add_argument('--keyword', nargs='+', metavar='WORD', help='title or company contains any of these words')
    f.add_argument('--exclude', nargs='+', metavar='WORD', help='drop titles/companies containing any of these')
    f.add_argument('--status', nargs='+', metavar='STATUS', help='e.g. "To contact" (useful with --previous)')
    f.add_argument('--review', action='store_true', help='only rows with Medium/Low grouping confidence')
    f.add_argument('--limit', type=int, metavar='N', help='keep only the first N (highest priority first)')
    f.add_argument('--name', default='Filtered_Connections', help='file name for the filtered output')
    f.add_argument('--filtered-only', action='store_true', help='skip rewriting the full workbook')
    a = ap.parse_args()

    os.makedirs(a.out_dir, exist_ok=True)
    df, stats = clean(a.csv)
    df = group_all(df)

    extra = []
    if a.previous:
        df, matched, kept = apply_previous(df, a.previous)
        print(f'Carried over tracking for {matched:,} people from {a.previous} ({kept} manual Group/Priority edits kept)')
        extra.append(f'Tracking carried over from {os.path.basename(a.previous)} for {matched:,} people.')

    print(f"Rows in export: {stats['raw']:,} | empty removed: {stats['removed_empty']} | kept: {stats['kept']:,}")
    print(f"Names cleaned: {stats['names_changed']:,} | valid emails: {stats['emails']}")
    print('\nConnections per group            total     A     B     C   to review')
    counts = pd.crosstab(df['Group'], df['Priority']).reindex(ORDER).fillna(0).astype(int)
    review = df[df['Confidence'] != 'High'].groupby('Group').size().reindex(ORDER).fillna(0).astype(int)
    for g, row in counts.iterrows():
        print(f"  {g:<30} {row.sum():>5} {row.get('A', 0):>5} {row.get('B', 0):>5} {row.get('C', 0):>5} {review[g]:>8}")

    if not a.filtered_only:
        xlsx, csv = build_full(df, stats, a.out_dir, extra)
        print(f'\nSaved: {xlsx}\nSaved: {csv}')

    if filters_used(a):
        sub = apply_filters(df, a)
        desc = describe_filters(a)
        x2, c2 = build_filtered(sub, desc, a.out_dir, a.name)
        print(f'\nFilter ({desc}): {len(sub):,} connections')
        if len(sub):
            print(sub[['Full Name', 'Position', 'Company', 'Priority']].head(10).to_string(index=False, max_colwidth=40))
            if len(sub) > 10:
                print(f'  … and {len(sub) - 10:,} more')
        print(f'Saved: {x2}\nSaved: {c2}')

    print('\nTip: open the .xlsx in Excel/LibreOffice so the Overview formulas calculate.')
