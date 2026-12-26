"""Workbooks of the `connections` command."""
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from ..people.rules import ORDER, SHORT


# =============================================================================
# 5. EXCEL OUTPUT
# =============================================================================

FONT = 'Arial'


HEAD_FONT = Font(name=FONT, bold=True, color='FFFFFF')


HEAD_FILL = PatternFill('solid', fgColor='1F3A5F')


BODY_FONT = Font(name=FONT, size=10)


LINK_FONT = Font(name=FONT, size=10, color='1155CC', underline='single')


PRIO_FILL = {'A': PatternFill('solid', fgColor='D9EAD3'),
             'B': PatternFill('solid', fgColor='FFF2CC'),
             'C': PatternFill('solid', fgColor='EFEFEF')}


CONF_FONT = {'High': Font(name=FONT, size=10, color='38761D'),
             'Medium': Font(name=FONT, size=10, color='B45F06'),
             'Low': Font(name=FONT, size=10, color='CC0000')}


# Columns A-L keep the same letters as before (the Overview formulas use D, E, G, J).
# (header, width, source column in the dataframe)
COLS = [('Full Name', 24, 'Full Name'), ('Company', 28, 'Company'), ('Position', 40, 'Position'),
        ('Group', 24, 'Group'), ('Priority', 9, 'Priority'), ('Why reach out', 40, 'Why reach out'),
        ('Email', 32, 'Email'), ('LinkedIn URL', 44, 'URL'), ('Connected On', 13, 'Connected On'),
        ('Status', 14, 'Status'), ('Date Contacted', 14, 'Date Contacted'), ('Notes', 30, 'Notes'),
        ('Seniority', 17, 'Seniority'), ('Language', 10, 'Language'), ('Confidence', 12, 'Confidence'),
        ('Matched on', 22, 'Matched on'), ('Also fits', 36, 'Also fits'),
        ('Auto Group', 24, 'Auto Group'), ('Auto Priority', 12, 'Auto Priority')]


HIDDEN = ('Auto Group', 'Auto Priority')   # used by --previous to detect your manual edits


STATUSES = '"To contact,Messaged,Replied,Call booked,Not relevant"'


GROUP_LIST = '"' + ','.join(g.replace(',', '') for g in ORDER) + '"'


def write_contact_sheet(ws, df):
    for i, (name, width, _) in enumerate(COLS, 1):
        c = ws.cell(1, i, name)
        c.font, c.fill = HEAD_FONT, HEAD_FILL
        c.alignment = Alignment(vertical='center')
        L = get_column_letter(i)
        ws.column_dimensions[L].width = width
        if name in HIDDEN:
            ws.column_dimensions[L].hidden = True
    ws.freeze_panes = 'B2'
    dv = DataValidation(type='list', formula1=STATUSES, allow_blank=True)
    dvp = DataValidation(type='list', formula1='"A,B,C"', allow_blank=False)
    ws.add_data_validation(dv)
    ws.add_data_validation(dvp)

    pos = {name: i for i, (name, _, _) in enumerate(COLS, 1)}
    for r, (_, rec) in enumerate(df.iterrows(), 2):
        for i, (name, _, src) in enumerate(COLS, 1):
            v = rec.get(src, '')
            if src == 'Connected On':
                v = v.to_pydatetime() if pd.notna(v) else None
            elif pd.isna(v):
                v = ''
            ws.cell(r, i, v).font = BODY_FONT
        ws.cell(r, pos['Priority']).fill = PRIO_FILL.get(rec['Priority'], PRIO_FILL['C'])
        ws.cell(r, pos['Priority']).alignment = Alignment(horizontal='center')
        ws.cell(r, pos['Connected On']).number_format = 'DD MMM YYYY'
        ws.cell(r, pos['Confidence']).font = CONF_FONT.get(rec['Confidence'], BODY_FONT)
        if rec['URL']:
            ws.cell(r, pos['LinkedIn URL']).hyperlink = rec['URL']
            ws.cell(r, pos['LinkedIn URL']).font = LINK_FONT
        if rec['Email']:
            ws.cell(r, pos['Email']).hyperlink = 'mailto:' + rec['Email']
            ws.cell(r, pos['Email']).font = LINK_FONT

    last = max(len(df) + 1, 2)
    dv.add(f'J2:J{last}')
    dvp.add(f'E2:E{last}')
    ws.auto_filter.ref = f'A1:{get_column_letter(len(COLS) - len(HIDDEN))}{last}'


def write_overview(ws, stats, extra_lines=()):
    ws['A1'] = 'LinkedIn Connections – Outreach Overview'
    ws['A1'].font = Font(name=FONT, bold=True, size=14)
    ws['A2'] = (f"Source: LinkedIn Connections.csv export ({stats['raw']:,} rows). {stats['removed_empty']} empty rows "
                f"(deleted/hidden accounts) removed → {stats['kept']:,} connections.")
    ws['A3'] = ('Priority: A = reach out first (tech hiring managers, tech recruiters, tech founders, '
                'Java/Angular/full-stack peers) · B = worth a message · C = low relevance for a dev job/freelance search.')
    ws['A4'] = ('Edit only Status / Date Contacted / Notes (and Group or Priority if a row is misfiled) — '
                'this table counts from the "All Connections" tab.')
    for c in ('A2', 'A3', 'A4'):
        ws[c].font = Font(name=FONT, size=10, italic=True)

    headers = ['Group', 'Total', 'Priority A', 'Priority B', 'Priority C', 'With email', 'Messaged+', 'Replied+',
               'To review']
    for i, h in enumerate(headers, 1):
        c = ws.cell(6, i, h)
        c.font, c.fill = HEAD_FONT, HEAD_FILL

    AC = "'All Connections'"
    for r, g in enumerate(ORDER, 7):
        ws.cell(r, 1, g).font = Font(name=FONT, bold=True)
        ws.cell(r, 2, f'=COUNTIF({AC}!$D:$D,$A{r})')
        for j, p in enumerate('ABC'):
            ws.cell(r, 3 + j, f'=COUNTIFS({AC}!$D:$D,$A{r},{AC}!$E:$E,"{p}")')
        ws.cell(r, 6, f'=COUNTIFS({AC}!$D:$D,$A{r},{AC}!$G:$G,"?*")')
        ws.cell(r, 7, f'=COUNTIFS({AC}!$D:$D,$A{r},{AC}!$J:$J,"Messaged")+H{r}')
        ws.cell(r, 8, f'=COUNTIFS({AC}!$D:$D,$A{r},{AC}!$J:$J,"Replied")'
                      f'+COUNTIFS({AC}!$D:$D,$A{r},{AC}!$J:$J,"Call booked")')
        ws.cell(r, 9, f'=COUNTIFS({AC}!$D:$D,$A{r},{AC}!$O:$O,"<>High")')
        for j in range(2, 10):
            ws.cell(r, j).font = Font(name=FONT, size=10)

    tr = 7 + len(ORDER)
    ws.cell(tr, 1, 'Total').font = Font(name=FONT, bold=True)
    for j in range(2, 10):
        L = get_column_letter(j)
        ws.cell(tr, j, f'=SUM({L}7:{L}{tr - 1})').font = Font(name=FONT, bold=True)
    ws.column_dimensions['A'].width = 30
    for L in 'BCDEFGHI':
        ws.column_dimensions[L].width = 12

    notes = [
        'What was cleaned:',
        '• Names: removed emojis, credentials (PhD, MBA, PMP®…), pronouns and nicknames in brackets; '
        'fixed ALL-CAPS / all-lowercase into normal capitalisation.',
        f"• Emails: trimmed, lower-cased and format-checked; {stats['emails']} valid addresses "
        f"({stats['emails_fixed']} reformatted, {stats['emails_invalid']} invalid dropped).",
        '• Text: stripped stray/non-breaking spaces in Company/Position; fixed "CE0" → "CEO".',
        f"• Removed {stats['removed_empty']} completely empty rows (accounts that are deleted or hide their data).",
        'Columns M–Q: Seniority, guessed message Language (FR/EN), Confidence of the grouping, the keyword it '
        'Matched on, and other groups the title Also fits.',
        '"To review" = rows with Medium/Low confidence (mixed roles or no clear keyword): check these by hand.',
        *extra_lines,
    ]
    for i, t in enumerate(notes):
        ws.cell(tr + 2 + i, 1, t).font = Font(name=FONT, size=10, bold=(i == 0))


def build_full(df, stats, out_dir, extra_lines=()):
    wb = Workbook()
    write_overview(wb.active, stats, extra_lines)
    wb.active.title = 'Overview'
    emails = df[df['Email'] != ''].sort_values(['Priority', 'g_ord'])
    write_contact_sheet(wb.create_sheet('All Connections'), df)
    write_contact_sheet(wb.create_sheet('Email List'), emails)
    write_contact_sheet(wb.create_sheet('Priority A'), df[df['Priority'] == 'A'])
    write_contact_sheet(wb.create_sheet('To Review'), df[df['Confidence'] != 'High'])
    for g in ORDER:
        write_contact_sheet(wb.create_sheet(SHORT[g]), df[df['Group'] == g])
    xlsx = os.path.join(out_dir, 'LinkedIn_Connections_Grouped.xlsx')
    csv = os.path.join(out_dir, 'Clean_Email_List.csv')
    wb.save(xlsx)
    emails[['Full Name', 'Email', 'Company', 'Position', 'Group', 'Priority', 'Language']].to_csv(
        csv, index=False, encoding='utf-8-sig')
    return xlsx, csv


def build_filtered(sub, desc, out_dir, name):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Filtered'
    write_contact_sheet(ws, sub)
    info = wb.create_sheet('About')
    info['A1'] = 'Filtered connections'
    info['A1'].font = Font(name=FONT, bold=True, size=14)
    info['A2'] = f'Filters: {desc}'
    info['A3'] = f'{len(sub):,} connections'
    for c in ('A2', 'A3'):
        info[c].font = Font(name=FONT, size=10)
    info.column_dimensions['A'].width = 100
    xlsx = os.path.join(out_dir, name + '.xlsx')
    csv = os.path.join(out_dir, name + '.csv')
    wb.save(xlsx)
    cols = ['Full Name', 'Company', 'Position', 'Group', 'Priority', 'Seniority', 'Language', 'Email', 'URL',
            'Connected On', 'Status', 'Notes']
    sub[cols].rename(columns={'URL': 'LinkedIn URL'}).to_csv(csv, index=False, encoding='utf-8-sig',
                                                              date_format='%Y-%m-%d')
    return xlsx, csv
