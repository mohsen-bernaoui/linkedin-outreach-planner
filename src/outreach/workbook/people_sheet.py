"""All Connections: everyone, and the one place you edit. Other sheets read it with formulas."""
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter

from .. import config
from .settings_sheet import ref
from .style import dropdown, fill, header, link, put

NAME = 'All Connections'
SHEET = f"'{NAME}'"
RESUMES_SENT = ('AI EN', 'AI FR', 'Java EN', 'Java FR', 'FullStack EN', 'FullStack FR')

# header, width, record key (None = formula). The first 19 are the columns of your old workbook.
COLUMNS = [
    ('Full Name', 24, 'name'), ('Company', 26, 'company'), ('Position', 40, 'position'), ('Group', 24, 'group'),
    ('Priority', 9, 'group_priority'), ('Why reach out', 34, 'why'), ('Email', 28, 'email'), ('LinkedIn URL', 40, 'url'),
    ('Connected On', 13, 'connected'), ('Status', 15, 'status'), ('Date Contacted', 14, 'last'), ('Notes', 28, 'notes'),
    ('Seniority', 16, 'seniority'), ('Language', 10, 'lang'), ('Confidence', 11, 'confidence'),
    ('Matched on', 18, 'matched'), ('Also fits', 24, 'also'), ('Auto Group', 18, 'auto_group'),
    ('Auto Priority', 10, 'auto_priority'),
    ('Outcome', 15, 'outcome'), ('Resume sent', 13, 'resume_sent'), ('Remind on', 12, 'remind'),
    ('Role', 20, 'role'), ('Segment', 14, 'segment'), ('Tier', 7, 'tier'), ('Why first', 30, 'why_first'),
    ('First message', 17, 'base_type'), ('Message type', 19, None), ('Message', 70, None),
    ('Resume to send', 34, None), ('Next action', 19, None), ('Due', 11, None), ('First name', 12, 'first'),
    ('Job title', 26, 'job'), ('Job link', 18, 'job_url'), ('Applied month', 10, 'month'),
    ('Applied year', 8, 'year'), ('Skill 1', 11, 'skill1'), ('Skill 2', 11, 'skill2'), ('Project', 22, 'project'),
    ('Draft reply', 40, 'draft'), ('Headline now', 40, 'headline'), ('Title source', 18, 'title_source'),
    ('Location', 18, 'location'), ('New', 6, 'new'), ('Auto status', 12, 'auto_status'),
    ('First sent', 11, 'first_sent'), ('Resume track', 9, 'resume'), ('n_due', 6, None),
]
COL = {name: get_column_letter(i) for i, (name, _, _) in enumerate(COLUMNS, 1)}
EDITABLE = ('Group', 'Priority', 'Status', 'Date Contacted', 'Notes', 'Language', 'Outcome', 'Resume sent',
            'Remind on', 'Skill 1', 'Skill 2', 'Project', 'Draft reply')
HIDDEN = ('Auto Group', 'Auto Priority', 'Auto status', 'First sent', 'Resume track', 'n_due')
DATES = ('connected', 'last', 'remind', 'first_sent')


def area(name, last):
    return f'{SHEET}!${COL[name]}$2:${COL[name]}${last}'


def formulas(row):
    c = {name: f'{letter}{row}' for name, letter in COL.items()}
    status, outcome, last = c['Status'], c['Outcome'], c['Date Contacted']
    action, remind, lang = c['Next action'], c['Remind on'], c['Language']
    out = {
        'Next action': (
            f'=IF(AND({remind}<>"",{status}<>"Closed",{status}<>"Skip",N({last})<N({remind})),"Reminder",'
            f'IF({last}="","",IF(AND({status}="Replied",{outcome}="Door open"),"Open door check-in",'
            f'IF({status}="Sent","Follow-up 1",IF(AND({status}="Followed up",OR(N({c["First sent"]})=0,'
            f'N({c["First sent"]})>={ref("Routine starts")})),"Last note","")))))'),
        'Due': (
            f'=IF({action}="","",IF({action}="Reminder",{remind},IF({action}="Open door check-in",'
            f'MAX({ref("Routine starts")},{last}+14),IF({action}="Follow-up 1",{last}+{ref("Days to follow-up 1")},'
            f'{last}+{ref("Days to last note")}))))'),
        'Message type': (f'=IF({action}="Reminder","Follow-up 1",IF({action}<>"",{action},'
                         f'IF({status}<>"To contact","",{c["First message"]}&"")))'),
        'Resume to send': (f'=IF({c["First message"]}="","","{config.RESUME_PREFIX}_"&{c["Resume track"]}&"_"'
                           f'&IF({lang}="FR","FR","EN")&".pdf")'),
    }
    text = f'VLOOKUP({c["Message type"]}&"|"&{lang},Templates!$A:$D,4,FALSE)'
    company, job = c['Company'], c['Job title']
    fields = {
        '{name}': c['First name'],
        '{company}': f'IF({company}="",IF({lang}="FR","votre entreprise","your company"),{company})',
        '{job}': job, '{skill1}': c['Skill 1'], '{skill2}': c['Skill 2'], '{project}': c['Project'],
        '{month}': c['Applied month'], '{year}': c['Applied year'],
    }
    for placeholder, value in fields.items():
        text = f'SUBSTITUTE({text},"{placeholder}",{value})'
    draft = c['Draft reply']
    out['Message'] = f'=IF(AND({draft}<>"",{status}="Replied"),{draft},IF({c["Message type"]}="","",IFERROR({text},"")))'
    out['n_due'] = f'=N({COL["n_due"]}{row - 1})+IF(AND({c["Due"]}<>"",N({c["Due"]})<=TODAY()),1,0)'
    return out


def build(wb, people):
    """Returns the last data row."""
    ws = wb.create_sheet(NAME)
    header(ws, [n for n, _, _ in COLUMNS], [w for _, w, _ in COLUMNS])
    for name in EDITABLE:
        ws[f'{COL[name]}1'].fill = fill('C55A11')
    for row, person in enumerate(people, 2):
        computed = formulas(row)
        for i, (name, _, key) in enumerate(COLUMNS, 1):
            if key is None:
                ws.cell(row, i, computed[name])
                continue
            value = person[key]
            if key == 'new':
                value = 'new' if value else ''
            if value in ('', None, 0):
                continue
            cell = put(ws, row, i, value)
            if key in DATES:
                cell.number_format = 'yyyy-mm-dd'
            if key in ('url', 'job_url'):
                link(cell, value)
            if key == 'email':
                link(cell, 'mailto:' + value)
        ws[f'{COL["Due"]}{row}'].number_format = 'yyyy-mm-dd'
    last = max(len(people) + 1, 2)
    for name in HIDDEN:
        ws.column_dimensions[COL[name]].hidden = True
    ws.auto_filter.ref = f'A1:{COL["Resume track"]}{last}'
    for name, options in (('Status', config.STATUSES), ('Outcome', config.OUTCOMES), ('Language', ('EN', 'FR')),
                          ('Priority', ('A', 'B', 'C')), ('Resume sent', RESUMES_SENT)):
        dropdown(ws, f'{COL[name]}2:{COL[name]}{last}', options)

    def highlight(name, formula, color):
        ws.conditional_formatting.add(f'{COL[name]}2:{COL[name]}{last}',
                                      FormulaRule(formula=[formula], fill=fill(color)))

    for value, color in (('A', 'D9EAD3'), ('B', 'FFF2CC')):
        highlight('Priority', f'{COL["Priority"]}2="{value}"', color)
    highlight('Tier', f'{COL["Tier"]}2="Hot"', 'F4B6B6')
    highlight('Tier', f'{COL["Tier"]}2="Warm"', 'FCE4B3')
    highlight('Due', f'AND({COL["Due"]}2<>"",N({COL["Due"]}2)<=TODAY())', 'F4B6B6')
    highlight('Status', f'{COL["Status"]}2="Replied"', 'C6EFCE')
    highlight('Status', f'OR({COL["Status"]}2="Sent",{COL["Status"]}2="Followed up")', 'DDEBF7')
    return last
