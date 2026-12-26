"""Analytics: eleven charts, each fed by a small table of formulas on this sheet."""
import datetime as dt
from collections import Counter

from openpyxl.chart import BarChart, LineChart, Reference

from .. import config
from ..analysis import summary
from ..ingest.export import url_key
from ..jobs.flags import OTHER_SKILLS, PLATFORM_SKILLS, found
from ..people.rules import ORDER
from ..people.score import resume_track
from .people_sheet import SHEET, area
from .style import BOLD, HEAD_FILL, HEAD_FONT, TITLE, put, tidy_chart

BLOCK_ROWS = 24      # room each chart needs
MONTHS = 12
# Asked in postings, beyond the skills used to judge whether a job fits.
MORE_SKILLS = {
    'PyTorch': r'pytorch', 'TensorFlow': r'tensorflow', 'LangChain': r'langchain|langgraph',
    'Vector database': r'vector (data|db|store|search)|pinecone|qdrant|weaviate|chroma|pgvector|faiss',
    'Kubernetes': r'kubernetes|\bk8s\b', 'AWS': r'\baws\b|amazon web services', 'PostgreSQL': r'postgres',
    'Java': r'\bjava\b', 'Django': r'django', 'Kafka': r'kafka', 'Terraform': r'terraform',
}
NOT_COMPANIES = {'freelance', 'indépendant', 'independant', 'confidentiel', 'confidential', 'self employed',
                 'self-employed', 'freelancer'}
CITY_COUNTRY = {'paris': 'France', 'strasbourg': 'France', 'zürich': 'Switzerland', 'zurich': 'Switzerland',
                'tunis': 'Tunisia', 'bruges': 'Belgium'}


def country(location):
    if not location:
        return 'Not checked yet'
    last = str(location).split(',')[-1].strip()
    return next((c for city, c in CITY_COUNTRY.items() if city in last.lower()), last)


class Page:
    """Stacks table-and-chart blocks down the sheet."""

    def __init__(self, ws):
        self.ws, self.row = ws, 3
        for letter, width in zip('ABCDEF', (30, 14, 14, 14, 14, 3)):
            ws.column_dimensions[letter].width = width

    def block(self, title, names, rows, kind='bar', stacked=False, horizontal=False, note=''):
        """rows: [(label, value or formula, ...)]."""
        ws, top = self.ws, self.row
        ws.cell(top, 1, title).font = TITLE
        if note:
            ws.cell(top + 1, 1, note)
        head = top + 2
        for column, name in enumerate(names, 1):
            cell = ws.cell(head, column, name)
            cell.font, cell.fill = HEAD_FONT, HEAD_FILL
        for offset, values in enumerate(rows, head + 1):
            if str(values[0]).startswith('="'):
                ws.cell(offset, 1, values[0])     # our own label formula
            else:
                put(ws, offset, 1, values[0])
            for column, value in enumerate(values[1:], 2):
                cell = ws.cell(offset, column, value)     # our own formulas and numbers
                if names[column - 1].endswith('rate'):
                    cell.number_format = '0%'
        last = head + max(len(rows), 1)
        chart = LineChart() if kind == 'line' else BarChart()
        chart.title, chart.width, chart.height = title, 22, max(10, len(rows) * 0.55 if horizontal else 10)
        columns = [i for i, n in enumerate(names, 1) if i > 1 and not n.endswith('rate')]
        if all(n.endswith('rate') for n in names[1:]):
            columns = list(range(2, len(names) + 1))
        for column in columns:
            chart.add_data(Reference(ws, min_col=column, min_row=head, max_row=last), titles_from_data=True)
        chart.set_categories(Reference(ws, min_col=1, min_row=head + 1, max_row=last))
        tidy_chart(chart, horizontal)
        if kind == 'bar':
            chart.type = 'bar' if horizontal else 'col'
            if stacked:
                chart.grouping, chart.overlap = 'stacked', 100
        ws.add_chart(chart, f'G{top}')
        self.row = top + max(BLOCK_ROWS, len(rows) + 6, int(chart.height * 2) + 3)


def _months(today):
    first = today.replace(day=1)
    out = []
    for _ in range(MONTHS):
        out.append(first)
        first = (first - dt.timedelta(days=1)).replace(day=1)
    return out[::-1]


def _next_month(day):
    return (day.replace(day=28) + dt.timedelta(days=4)).replace(day=1)


def _between(start, end):
    return f'">="&DATE({start.year},{start.month},1)', f'"<"&DATE({end.year},{end.month},1)'


def build(wb, data, last, job_rows, listed, shown):
    ws = wb.create_sheet('Analytics')
    ws['A1'] = 'Analytics (tables update as you edit All Connections; export facts update on rebuild)'
    ws['A1'].font = BOLD
    page = Page(ws)
    status, outcome = area('Status', last), area('Outcome', last)
    group, priority = area('Group', last), area('Priority', last)

    def messaged(*cond):
        extra = ''.join(f',{r},{v}' for r, v in cond)
        total = f'COUNTIFS({extra[1:]})' if cond else f'COUNTA({status})'
        return f'{total}-(' + '+'.join(f'COUNTIFS({status},"{s}"{extra})' for s in config.NOT_SENT) + ')'

    def rate(row_label_range):
        cond = row_label_range
        return f'=IFERROR((COUNTIFS({outcome},"?*"{"".join(f",{r},{v}" for r, v in [cond])}))/({messaged(cond)}),0)'

    # 1. groups by priority
    page.block('Connections by group and priority', ['Group', 'A', 'B', 'C'],
               [(g, *(f'=COUNTIFS({group},"{g}",{priority},"{p}")' for p in 'ABC')) for g in ORDER],
               stacked=True, horizontal=True)

    # 2. new connections per month
    connected = area('Connected On', last)
    rows = []
    for month in _months(data['today']):
        start, end = _between(month, _next_month(month))
        rows.append((f'{month:%b %Y}', f'=COUNTIFS({connected},{start},{connected},{end})'))
    page.block('New connections per month', ['Month', 'Connections'], rows)

    # 3. invitations
    sent, accepted = Counter(), Counter()
    keys = {p['key'] for p in data['people'] if p['group']}
    for i in data['invitations']:
        if i.get('Direction') != 'OUTGOING':
            continue
        try:
            when = dt.datetime.strptime(i['Sent At'].split(',')[0].strip(), '%m/%d/%y').date().replace(day=1)
        except (ValueError, KeyError):
            continue
        sent[when] += 1
        accepted[when] += url_key(i.get('inviteeProfileUrl')) in keys
    page.block('Invitations sent and accepted per month', ['Month', 'Sent', 'Accepted'],
               [(f'{m:%b %Y}', sent[m], accepted[m]) for m in _months(data['today'])])

    # 4. funnel
    page.block('Funnel', ['Stage', 'People'], [
        ('Connected', f'=COUNTA({group})-COUNTBLANK({group})'),
        ('Messaged', f'={messaged()}'),
        ('Replied', f'=COUNTIF({outcome},"?*")'),
        ('Door open', '=' + '+'.join(f'COUNTIF({outcome},"{o}")' for o in config.POSITIVE)),
        ('Interview', f'=COUNTIF({outcome},"Interview")+COUNTIF({status},"Meeting")'),
    ], horizontal=True)

    # 5. reply rate
    segment, language, resume = area('Segment', last), area('Language', last), area('Resume sent', last)
    rows = [(g, rate((group, f'"{g}"'))) for g in ORDER]
    rows += [(f'Segment: {s}', rate((segment, f'"{s}"'))) for s in config.SEGMENTS]
    rows += [(f'Language: {code}', rate((language, f'"{code}"'))) for code in ('EN', 'FR')]
    rows += [(f'Resume: {name}', rate((resume, f'"{name} *"'))) for name in ('AI', 'Java', 'FullStack')]
    conditions = [(group, f'"{g}"') for g in ORDER] + [(segment, f'"{s}"') for s in config.SEGMENTS]
    conditions += [(language, f'"{code}"') for code in ('EN', 'FR')]
    conditions += [(resume, f'"{name} *"') for name in ('AI', 'Java', 'FullStack')]
    rows = [(f'="{label} (n="&({messaged(cond)})&")"', value) for (label, value), cond in zip(rows, conditions)]
    page.block('Reply rate by group, language and resume', ['Slice', 'Reply rate'], rows, horizontal=True,
               note='Resume rows fill as you record "Resume sent". Compare after about 80 sends.')

    # 6. outcomes
    page.block('Reply outcomes', ['Outcome', 'People'],
               [(o, f'=COUNTIF({outcome},"{o}")') for o in config.OUTCOMES], horizontal=True)

    # 7. messages per week against plan
    first_sent = area('First sent', last)
    start = config.CAMPAIGN_START - dt.timedelta(days=config.CAMPAIGN_START.weekday())
    weeks = [start + dt.timedelta(weeks=i) for i in range(12)]
    plan = config.DAILY_LIMIT * 5
    page.block('New people messaged per week against the plan', ['Week of', 'Sent', 'Plan'], [
        (f'{w:%d %b}', f'=COUNTIFS({first_sent},">="&DATE({w.year},{w.month},{w.day}),'
                       f'{first_sent},"<"&DATE({w.year},{w.month},{w.day})+7)'
                       f'+COUNTIFS({area("Date Contacted", last)},">="&DATE({w.year},{w.month},{w.day}),'
                       f'{area("Date Contacted", last)},"<"&DATE({w.year},{w.month},{w.day})+7,{first_sent},"")',
         plan if w >= config.ROUTINE_START else 0) for w in weeks])

    # 8. top companies
    companies = Counter(p['company'] for p in data['people']
                        if p['company'] and p['group'] and p['company'].lower() not in NOT_COMPANIES)
    company = area('Company', last)
    page.block('Top 20 companies by contacts', ['Company', 'Contacts', 'Messaged'],
               [(name, f'=COUNTIF({company},A{page.row + 3 + i})', f'={messaged((company, f"A{page.row + 3 + i}"))}')
                for i, (name, _) in enumerate(companies.most_common(20))], horizontal=True)

    # 9. postings by role and country
    tracks = ('AI', 'Java', 'FullStack')
    places = Counter((country(j.get('location')), j['resume']) for j in job_rows)
    countries = [c for c, _ in Counter(country(j.get('location')) for j in job_rows).most_common(10)]
    page.block('Postings by role and country', ['Country', *tracks],
               [(c, *(places[(c, t)] for t in tracks)) for c in countries], stacked=True, horizontal=True)

    # 10. skills asked: listed on a resume, and shown in real work
    patterns = {**PLATFORM_SKILLS, **OTHER_SKILLS, **MORE_SKILLS}
    described = [j for j in data['jobs'] if j.get('description')]
    asked = Counter(s for j in described for s in found(patterns, j['description']))
    total = max(len(described), 1)
    page.block('Skills asked in postings against your resumes',
               ['Skill', 'Asked rate', 'In your skills lists rate', 'Shown in a role or project rate'],
               [(skill, count / total, int(bool(found({skill: patterns[skill]}, listed))),
                 int(bool(found({skill: patterns[skill]}, shown)))) for skill, count in asked.most_common(20)],
               horizontal=True,
               note='Listed but not shown (third column 0) is your practice list: build something with it '
                    'before an interview.')

    # 11. applications per month
    applied = Counter(a['date'].replace(day=1) for a in data['applications'] if a['date'])
    page.block('Applications per month', ['Month', 'Applications'],
               [(f'{m:%b %Y}', applied[m]) for m in sorted(applied)[-18:]])

    # pacing table kept for reference
    peaks = summary.pacing(data)
    if peaks:
        top = page.row
        ws.cell(top, 1, 'Busy days (account was limited twice after bursts)').font = BOLD
        for row, values in enumerate([('Day', 'Messages', 'Most in one hour'), *peaks], top + 1):
            for column, value in enumerate(values, 1):
                put(ws, row, column, value)
