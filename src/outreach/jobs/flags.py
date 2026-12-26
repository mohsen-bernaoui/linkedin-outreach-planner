"""Read a posting: which of your skills it asks for, and what would rule you out."""
import re

# Skills a message may say you used on a recent project. Edit these two lists to match your own stack.
PLATFORM_SKILLS = {
    'RAG': r'\brag\b|retrieval[- ]augmented',
    'FastAPI': r'\bfastapi\b',
    'React': r'\breact(\.js|js)?\b',
    'Node.js': r'\bnode(\.js|js)\b',
    'Python': r'\bpython\b',
    'LLM': r'\bllms?\b|large language models?',
    'MongoDB': r'\bmongo(db)?\b',
    'Docker': r'\bdocker\b',
}
OTHER_SKILLS = {
    'TypeScript': r'\btypescript\b',
    'JavaScript': r'\bjavascript\b',
    'Angular': r'\bangular\b',
    'Spring Boot': r'\bspring ?boot\b',
    'GraphQL': r'\bgraphql\b',
    'SQL': r'\bsql\b',
    'Express': r'\bexpress(\.js|js)\b',
    'CI/CD': r'\bci ?/ ?cd\b',
    'Azure': r'\bazure\b',
}
DEV_TITLE = (r'develop|développeu|engineer|ingénieur|full.?stack|software|\bai\b|\bia\b|machine learning|'
             r'python|react|node|back.?end|front.?end|\bweb\b')
INTERN = r'\b(intern|internship|stage|stagiaire|alternance|alternant|apprentice|apprenti)\b'
SENIOR = r'\b(senior|sr|lead|principal|staff|head|architect|architecte|confirmé|manager|director)\b'
YEARS = r'\b([5-9]|1\d)\s*\+?\s*(?:years|yrs|ans|années|jahre)'
NO_PERMIT = (r'work permit|eu (?:citizens?|nationals?)|authori[sz]ed to work|right to work|'
             r'(?:no|not|without|unable to)[^.]{0,30}sponsor|permis de travail')
HELPS_MOVE = r'visa sponsorship|sponsor (?:your |a )?visa|relocation (?:package|support|assistance)'
GERMAN = r'\b(german|deutsch|deutschkenntnisse|allemand)\b'


def found(patterns, text):
    return [name for name, pattern in patterns.items() if re.search(pattern, text, re.I)]


def wanted_title(title):
    """Worth opening the posting: a developer role that is not senior and not an internship."""
    t = title or ''
    return bool(re.search(DEV_TITLE, t, re.I)) and not re.search(INTERN, t, re.I) and not re.search(SENIOR, t, re.I)


def assess(job):
    """Adds flags, skills, other_skills and fit ('Good', 'Check' or 'Skip') to a job."""
    title, text = job.get('title') or '', job.get('description') or ''
    flags, blockers = [], []
    if re.search(INTERN, title, re.I):
        blockers.append('Internship')
    if re.search(SENIOR, title, re.I) or re.search(YEARS, text, re.I):
        blockers.append('Senior')
    if re.search(GERMAN, f'{title} {text}', re.I) or len(re.findall(r'\bund\b', text)) > 5:
        blockers.append('German')
    if re.search(NO_PERMIT, text, re.I):
        blockers.append('Work permit')
    elif re.search(HELPS_MOVE, text, re.I):
        flags.append('Visa or relocation help')
    if job.get('seniority_level') == 'Mid-Senior level' and 'Senior' not in blockers:
        flags.append('Mid-senior level')

    skills, other = found(PLATFORM_SKILLS, text), found(OTHER_SKILLS, text)
    if blockers or not re.search(DEV_TITLE, title, re.I):
        fit = 'Skip'
    elif 'Mid-senior level' in flags or len(skills) + len(other) < 2:
        fit = 'Check'
    else:
        fit = 'Good'
    return {**job, 'flags': blockers + flags, 'skills': skills, 'other_skills': other, 'fit': fit}
