"""Keyword rules used to group, rank and tag connections."""
import re


# (pattern, replacement) applied in order on the normalised title
SYNONYMS = [
    # French feminine forms -> masculine, so one keyword covers both
    (r'directrice', 'directeur'), (r'fondatrice', 'fondateur'), (r'presidente', 'president'), (r'presidenta', 'president'),
    (r'gerante', 'gerant'), (r'ingenieure', 'ingenieur'), (r'developpeuse', 'developpeur'),
    (r'consultante', 'consultant'), (r'formatrice', 'formateur'), (r'chargee', 'charge'),
    (r'conseillere', 'conseiller'), (r'administratrice', 'administrateur'), (r'associee', 'associe'),
    (r'cheffe', 'chef'), (r'technicienne', 'technicien'),
    (r'enseignante', 'enseignant'), (r'chercheuse', 'chercheur'),
    # vice president is not a president / founder
    (r'vice ?-? ?president', ' vp '),
    # HR / people development before generic "development"
    (r'developpement (des )?(rh|ressources humaines|competences|talents|carriere)', ' hrdev '),
    (r'(talent|people|learning (and|&)|l&d|leadership|organizational|career) development', ' hrdev '),
    (r'developpement rh|rh developpement|hr development', ' hrdev '),
    # business development is sales, not software
    (r'business develop\w*|biz ?dev\w*|developpe?ment (commercial|des affaires|des ventes|international|business)',
     ' bizdev '),
    (r'developpeur (d )?affaires|business developer|charge (de )?developpement(?! (logiciel|web|informatique))',
     ' bizdev '),
    (r'developpement durable|sustainable development', ' sustainability '),
    (r'developpement (strategique|economique|territorial|local)', ' strategy '),
    # system / network admins are engineers, not board members
    (r'administrateur (systemes?|reseaux?|bases? de donnees|si|linux|windows)|system(s)? administrator|sysadmin',
     ' sysadmin '),
    (r'non ?-?executive director|administrateur (de societes?|independant)|board (member|director)|membre du conseil|management board|board of directors|conseil d ?administration|yonetim kurulu', ' boardmember '),
    (r'^ administrateur $', ' boardmember '),
    # assistants to an executive are not the executive
    (r'((executive|personal) assistant|assistant(e)?)( (de|du|of|to|a|aupres)( la| l| the| du)?)? (direction|ceo|pdg|dg|directeur|president|executive|manager|managing director|founder|board|dirigeant)s?|(executive|personal) assistant',
     ' execassistant '),
    (r'conseiller (strategique )?(du|de la|aupres du|of the|to the) (directeur|president|dg|ceo|ministre)', ' advisor '),
    # foreign / rare executive titles
    (r'geschaftsfuhrer\w*|imprenditore|amministratore delegato|diretor executivo|director general|directeur executif|'
     r'zaakvoerder|algemeen directeur|vd ', ' managing director '),
    (r' md ', ' managing director '), (r' cpto ', ' cto cpo '), (r' d ?ceo ', ' deputy ceo '),
    (r'entreneur|entrepeneur', 'entrepreneur'), (r'cofound', 'co-found'), (r'cofond', 'co-fond'),
    # HR specialities
    (r'compensation|benefits|payroll| paie |remuneration|gestion du personnel|administration du personnel', ' hr '),
    (r'psychologue du travail', ' hr '),
    # project management in other languages
    (r'projektmanag\w*|projectmanag\w*|gestione progetti', ' project manager '),
    # sales roles that contain engineering / development words
    (r'technical sales engineer|presales engineer|sales engineer|technical sales|ingenieur (d )?affaires|ingenieur commercial|technico-commercial',
     ' salesengineer '),
    (r'sales development|charge d ?affaires|business manager', ' bizdev '),
    # marketing projects belong to marketing, not product/project
    (r'(chef de |responsable )?projets? (marketing|digital|seo|communication|referencement)|'
     r'(marketing|communications?|seo) (project|program|product)s? manager|product marketing', ' marketing '),
    # other languages / spellings
    (r' socio | partenaire | vennoot ', ' partner '), (r'propriet(ario|aria|ari)', 'proprietaire'),
    (r'vendedor|verkoop\w*|venditore', ' sales '), (r'adviseur|adviser|advisor|consulente|asesor', ' advisor '),
    (r'gestion des carrieres|mobilite interne|career management', ' hr '),
    # typo seen in exports
    (r'marketng', 'marketing'),
]


_SYN = [(re.compile(p), r) for p, r in SYNONYMS]


# Order matters: the first group whose keywords match the title wins.
RULES = [
 ('Students & Interns', [
    r' stagiaire', r' intern(ship)? ', r' student', r' etudiant', r' pfe ', r'fin d ?etudes', r' alternan', r' apprenti',
    r' graduate (student|researcher|research|assistant|trainee) ', r' trainee ', r' eleve ingenieur', r' working student',
    r' werkstudent', r' stage ', r'^ stage', r' looking for (an )?(internship|opportunit)', r' a la recherche d',
    r' en recherche d', r' open to work', r' fresh graduate', r' jeune diplome']),
 ('Recruiters & HR', [
    r'recrut', r'recruit', r'talent', r'sourc(er|ing) ', r' head ?hunter', r'chasseu', r' hr ', r' rh ', r' drh ',
    r' hrdev ', r' human resource', r'ressources humaines', r' people (partner|ops|operations|manager|lead|director|team)',
    r' staffing', r' hrbp', r'acquisition specialist', r'resourcing', r' werving', r' rekryt', r'rekrutt', r' rpo ',
    r' placement', r'seleccion de personal', r' executive search', r' personnel ', r' hr-', r'-hr ']),
 ('CTOs & Tech Leaders', [
    r' cto ', r'chief technology', r'chief technical', r'chief information', r' cio ', r' ciso ', r' vp (of )?engineering',
    r' vp tech', r'head of (engineering|tech|it|software|development|dev|data|ai|product engineering|platform|r&d|infrastructure|cyber|security)',
    r'engineering (manager|director|lead)', r'directeur (technique|des systemes|informatique|it|si|r&d|du numerique|de la technologie|des technologies)',
    r' dsi ', r'responsable (informatique|technique|it|si|du developpement|r&d)', r' tech lead', r' technical lead',
    r' lead (developer|developpeur|dev|engineer|software|architect)', r' it (director|manager)', r' it lead',
    r'software architect', r'solutions? architect', r'architecte (logiciel|solution|si|technique|cloud|data)',
    r'(data|cloud|enterprise|system|technical|platform) architect', r' rssi', r' chief digital', r' chief ai',
    r' chief data', r' cdo ', r'director of (engineering|technology|it|software)', r' r&d (director|manager)',
    r'technical director', r' cto/', r'/cto ']),
 ('Founders & CEOs', [
    r'founder', r'fondateur', r'co-fond', r' ceo ', r'chief executive', r' pdg ', r' president ', r'directeur general',
    r'directeur-general', r' dg ', r'(?<!product) owner ', r'proprietaire', r' gerant', r' dirigeant', r'entrepreneur',
    r' managing director', r' general manager', r' chairman', r' chairwoman', r' chairperson', r' founding',
    r' startuper', r' business owner', r'eigenaar', r'chef d ?entreprise', r' dga ', r'delegue general',
    r' deputy ceo ', r' ceo/', r'/ceo ', r' ceo&', r'&ceo', r'solopreneur']),
 ('Executives & Directors', [
    r' cfo ', r'chief financial', r' coo ', r'chief operating', r' cmo ', r'chief marketing', r' cro ', r'chief revenue',
    r'chief commercial', r' cco ', r' chief ', r' daf ', r'administratif et financ', r'directeur financ', r'finance',
    r'financial', r'comptab', r'account(ant|ing)', r' audit', r'financial controll', r'controleur (de gestion|financ)',
    r'controle de gestion', r'tresor', r'treasur', r' vp ', r' svp ', r' evp ', r' managing partner', r' partner ',
    r' associe ', r' boardmember ', r' director', r' directeur', r' head of', r' country manager', r' investor',
    r' investisseur', r' venture', r' business angel', r' fund', r' private equity', r' banque', r' bank', r' invest',
    r' m&a', r' deal', r' secretaire general', r'commissaire aux comptes', r'risk manager', r'chef d ?agence', r'branch manager', r' plant manager', r' site lead', r'operations (manager|director|lead)']),
 ('Developers & Engineers', [
    r'developer', r'developpeur', r'development', r'developpement', r'programmer', r'programmeu', r'programming', r'programmation', r'software', r'logiciel',
    r'full ?-?stack', r'front ?-?end', r'back ?-?end', r' web ', r' mobile', r' java', r'angular', r' react', r' node',
    r'python', r' php', r' devops', r' sre ', r' cloud', r' data (engineer|scien|analy|architect)', r'analyste de donnees',
    r' data ', r' machine learning', r' ml ', r' ai ', r' ia ', r'intelligence artificielle', r'artificial intelligence',
    r' llm', r' qa ', r'test(eur|er|ing) ', r'automation', r'automatisation', r' cyber', r'securit', r' soc ', r' network',
    r'reseau', r' sysadmin ', r'system(s)? engineer', r'ingenieur', r' engineer', r'integrat(or|eur)', r' it ',
    r'informati', r' sap ', r' salesforce', r' odoo', r' erp', r' bi ', r'business intelligence', r'data analyst',
    r'analyste (data|bi|fonctionnel|programmeur)', r'business analyst', r'functional analyst', r' scrum', r' agile',
    r' embedded', r'embarque', r' iot', r'blockchain', r' web3', r' game dev', r' unity', r' technicien',
    r' support (engineer|technique)', r'finops', r' dba ', r' database', r'architect', r'openshift', r'kubernetes']),
 ('Product, Design & Project', [
    r' product', r' produit', r' ux', r'[ /]ui[ /]', r'design', r'graphi', r'project manager', r'chef de projet',
    r'chef de produit', r' pmo', r' program(me)? manager', r'project', r'projet', r' delivery', r' scrum master', r' po ',
    r'product owner', r' creative', r'creati', r' motion', r'video', r'photograph', r' artist', r' artiste']),
 ('Academia & Trainers', [
    r'professor', r'professeur', r'enseignant', r'teacher', r'lecturer', r'maitre (de )?(conference|assistant)',
    r'formateur', r' trainer', r'instruct', r'researcher', r'chercheu', r'research', r'recherche', r' phd',
    r'doctorant', r'doctoral', r' postdoc', r' academic', r' universit', r' faculty', r' coach', r' mentor', r'pedagog',
    r' tutor', r' enseignement', r' education', r' educat']),
 ('Marketing, Sales & BizDev', [
    r'marketing', r' sales', r'vente', r'vendeu', r'commercial', r' bizdev ', r'account (manager|executive|director)',
    r'accountmanager', r' growth', r'community', r'social media', r'content', r' seo', r' sea ', r' brand',
    r' communication', r' media', r' pr ', r'relations', r'customer', r' client', r' partnership', r'partenariat',
    r' key account', r' kam ', r' salesengineer ', r'search engine', r'communaute',
    r'digital (traffic )?manager', r'traffic manager', r'digital marketer', r'ingenieur d ?affaires', r' export',
    r' retail', r'e-?commerce', r' acheteur', r' purchas', r'achat', r' buyer', r' ads ', r'influen', r' copywrit',
    r' event', r'evenement', r' presales', r'avant-vente', r' trade', r'brand ambassad', r'advertis', r'promotion', r'publicit', r' speaker']),
 ('Consultants & Freelancers', [
    r'consult', r'freelance', r' independant', r' independent', r' advisor', r'conseil', r' expert',
    r' self-employed', r' auto-entrepreneur', r'portage']),
]


_RULES = [(g, [re.compile(p) for p in pats]) for g, pats in RULES]


# Company / title words that signal a tech company (used for Priority A/B)
TECH_CO = [r' ai ', r' ia ', r'tech', r'software', r'logiciel', r' saas', r' data', r'digital', r'numerique', r' cloud',
           r' labs? ', r' dev', r' it ', r'informatique', r' web', r' app', r' systems', r' solutions', r' consulting',
           r' esn ', r' ssii', r' cyber', r' automation', r' platform', r' studio', r' code', r' smart', r' robot', r'quantum',
           r'fintech', r'edtech', r'insurtech', r'proptech', r'healthtech', r'agritech', r' io ', r'innov', r' sofrecom',
           r' talan', r' capgemini', r' sopra', r' vermeg', r' telnet', r' wevioo', r' proxym', r' microsoft', r' google',
           r' amazon', r' oracle', r' ibm ', r' accenture', r' atos', r' ericsson', r' huawei', r' orange', r' sagemcom']


TECH_RECRUIT = [r' it ', r'tech', r'software', r'engineer', r'ingenieur', r'developer', r'developpeur', r' digital',
                r'numerique', r' esn', r'informati', r' data', r' cloud', r' ti ', r' ict', r' dev ', r' cyber']


# Recruitment agencies: anyone working there counts as a recruiter
RECRUIT_CO = [r'recruit', r'recrut', r'talent', r'staffing', r'randstad', r'michael page', r' hays ', r'adecco',
              r'manpower', r'experis', r' lhh ', r'robert half', r'page personnel', r'(?<!re)search ', r' rh ', r' hr ',
              r'interim', r'teksystems', r'headhunt', r'hunteed', r'walters people', r'robert walters', r'kelly services',
              r'aston carter', r'expectra', r'spring france', r'jobteq', r'harvey nash', r' hudson ']


# A title that fits several groups is usually fine ("Co-founder & CTO"). These combinations are
# the ones worth a manual look, so they get Confidence = Medium and land in the To Review tab.
CONFLICTS = {
    'Executives & Directors': {'Developers & Engineers'},
    'Developers & Engineers': {'Marketing, Sales & BizDev', 'Recruiters & HR'},
    'Product, Design & Project': {'Marketing, Sales & BizDev'},
    'Consultants & Freelancers': {'Developers & Engineers', 'Marketing, Sales & BizDev'},
}


SENIORITY = [
    ('Intern / Student', [r' stagiaire', r' intern', r' student', r' etudiant', r' pfe ', r' alternan', r' apprenti',
                          r' trainee ', r' werkstudent', r' stage ']),
    ('Executive', [r'founder', r'fondateur', r'co-fond', r' ceo ', r' cto ', r' cfo ', r' coo ', r' cmo ', r' cio ',
                   r' chief ', r' pdg ', r' president ', r' vp ', r' svp ', r' evp ', r'directeur general', r' dg ',
                   r' managing director', r' general manager', r' owner ', r' gerant', r' partner ', r' associe ',
                   r' chairman', r' dirigeant', r' boardmember ', r'entrepreneur']),
    ('Director / Head', [r' director', r' directeur', r' head of', r' head ']),
    ('Manager / Lead', [r' manager', r' lead', r' leader', r' responsable', r' chef ', r' supervis', r' superviseur',
                        r' coordinat', r' team leader']),
    ('Senior', [r' senior', r' sr ', r' principal', r' staff ', r' confirme', r' expert']),
    ('Junior', [r' junior', r' jr ', r' debutant', r' assistant', r' associate ', r' graduate']),
]


_SEN = [(lvl, [re.compile(p) for p in pats]) for lvl, pats in SENIORITY]


FR_WORDS = re.compile(
    r' (de|du|des|et|en|la|le|les|chez|pour|au|aux) |charge|responsable|directeur|fondateur|gerant|stagiaire|'
    r'ingenieur|developpeur|chef |pdg|co-fond|conseiller|recrutement|formateur|enseignant|associe|gestion|'
    r'societe|entreprise|conseil|technicien|comptable|professeur|etudiant|'
    r'president directeur|directeur general|ressources humaines|projet|produit|logiciel')


FR_CO = re.compile(r' (sarl|sas|sasu|eurl|sa|suarl|groupe|cabinet|societe|agence|ecole|universite|institut|banque) ')


WHY = {
    'Recruiters & HR': 'Can put you on open dev roles directly',
    'CTOs & Tech Leaders': 'Hiring manager for engineering; can judge your work',
    'Founders & CEOs': 'Possible freelance client or early-stage hire',
    'Executives & Directors': 'Decision-maker; ask for intro to their tech team',
    'Developers & Engineers': 'Peer referral and job tips',
    'Product, Design & Project': 'Works next to dev teams; knows who is hiring',
    'Academia & Trainers': 'Network, references, student/alumni leads',
    'Marketing, Sales & BizDev': 'Agencies/clients often need web builds; referral source',
    'Consultants & Freelancers': 'Subcontracting / partnership on client projects',
    'Students & Interns': 'Peer network; low priority for job leads',
    'Other Professionals': 'General network',
    'Unclassified (no title)': 'No headline - check profile before writing',
}


ORDER = ['CTOs & Tech Leaders', 'Recruiters & HR', 'Founders & CEOs', 'Developers & Engineers', 'Executives & Directors',
         'Consultants & Freelancers', 'Product, Design & Project', 'Marketing, Sales & BizDev', 'Academia & Trainers',
         'Students & Interns', 'Other Professionals', 'Unclassified (no title)']


SHORT = {'CTOs & Tech Leaders': 'CTOs & Tech', 'Recruiters & HR': 'Recruiters & HR', 'Founders & CEOs': 'Founders & CEOs',
         'Developers & Engineers': 'Developers', 'Executives & Directors': 'Executives',
         'Consultants & Freelancers': 'Consultants', 'Product, Design & Project': 'Product & Design',
         'Marketing, Sales & BizDev': 'Marketing & Sales', 'Academia & Trainers': 'Academia',
         'Students & Interns': 'Students', 'Other Professionals': 'Other', 'Unclassified (no title)': 'No Title'}
