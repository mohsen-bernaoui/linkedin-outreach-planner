"""Each person's role, outreach segment, message, resume, warmth and place in the queue."""
import re
from collections import Counter

from .classify import any_, canon, norm
from .rules import RECRUIT_CO, TECH_CO, TECH_RECRUIT

TIERS = {'Hot': 0, 'Warm': 1, 'Cold': 2}

# role -> (segment, message template). Listed from best to worst first contact at a company.
ROLES = {
    'Tech recruiter': ('Recruiter', 'Recruiter'),
    'HR / talent': ('Recruiter', 'HR'),
    'Agency': ('Recruiter', 'Agency'),
    'Tech leader': ('Hiring manager', 'Hiring manager'),
    'Executive at tech firm': ('Hiring manager', 'Hiring manager'),
    'Developer': ('Developer', 'Developer'),
    'Data / AI engineer': ('Developer', 'Data AI'),
    'IT consultant': ('Developer', 'Consultant'),
    'Founder': ('Founder', 'Founder'),
    'Executive / other': ('Referral', 'Referral'),
    'No job message': ('', ''),
}

DATA_AI = r' (ai|ia|ml|llm|nlp|genai|data scientist|data science|data engineer|data analyst|machine learning|' \
          r'deep learning|artificial intelligence|intelligence artificielle) '
JAVA = r' (java|spring|angular|j2ee|jee) '


def company_key(name):
    """Same company under slightly different spellings."""
    words = re.sub(r' (inc|ltd|llc|sas|sa|gmbh|group|groupe|bv|ag|plc|srl|sarl)(?= )', '', norm(name or ''))
    return re.sub(r'[^a-z0-9]', '', words)


def is_tech(company, position=''):
    return any_(canon(company), TECH_CO) or any_(canon(position), TECH_CO)


def role(group, company, position):
    if group == 'Recruiters & HR':
        if any_(canon(company), RECRUIT_CO):
            return 'Agency'
        tech = any_(canon(position), TECH_RECRUIT) or any_(canon(company), TECH_CO)
        return 'Tech recruiter' if tech else 'HR / talent'
    if group == 'CTOs & Tech Leaders':
        return 'Tech leader'
    if group == 'Developers & Engineers':
        return 'Data / AI engineer' if re.search(DATA_AI, norm(position)) else 'Developer'
    if group == 'Founders & CEOs':
        return 'Founder'
    if group == 'Consultants & Freelancers' and is_tech(company, position):
        return 'IT consultant'
    if group == 'Executives & Directors' and is_tech(company, position):
        return 'Executive at tech firm'
    if group in ('Executives & Directors', 'Consultants & Freelancers', 'Product, Design & Project',
                 'Marketing, Sales & BizDev', 'Other Professionals'):
        return 'Executive / other'
    return 'No job message'


def resume_track(*texts):
    """AI, Java or FullStack, from the first text that says which."""
    for text in texts:
        t = norm(text or '')
        if re.search(DATA_AI, t):
            return 'AI'
        if re.search(JAVA, t):
            return 'Java'
    return 'FullStack'


def tier(role_name, group_priority, position, company, has_job):
    seg = ROLES.get(role_name, ('', ''))[0]
    if not seg or seg == 'Referral':
        return 'Cold'
    if has_job and seg in ('Recruiter', 'Hiring manager'):
        return 'Hot'
    if seg == 'Recruiter':
        return 'Warm' if any_(canon(position), TECH_RECRUIT) or any_(canon(company), TECH_CO) else 'Cold'
    if seg == 'Developer':
        return 'Warm' if has_job or (group_priority == 'A' and is_tech(company)) else 'Cold'
    if seg == 'Founder':
        return 'Warm' if is_tech(company, position) else 'Cold'
    return 'Warm'


def queue_order(people, messaged_companies, referred):
    """Number people inside each segment. Companies you applied to, with an open job or named in a
    reply come first, then priority A, B, C; one person per company before a second one."""
    def base(p):
        near = p.get('near') or any(name in norm(p['company']) for name in referred)
        return (not near, p['group_priority'], TIERS[p['tier']],
                -(p['connected'].toordinal() if p['connected'] else 0), p['name'])

    for seg in {p['segment'] for p in people if p['segment']}:
        pool = sorted((p for p in people if p['segment'] == seg), key=base)
        seen = Counter({c: 1 for c in messaged_companies})
        for p in pool:
            company = company_key(p['company'])
            p['round'] = seen[company] if company else 0
            if company:
                seen[company] += 1
        pool.sort(key=lambda p: (p['round'], base(p)))
        for number, p in enumerate(pool, 1):
            p['order'] = number
