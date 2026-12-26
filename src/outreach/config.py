"""Paths, limits and search settings. Change values here."""
import datetime as dt
import os
from pathlib import Path

ROOT = Path(os.environ.get('OUTREACH_ROOT', '/app'))
DATA = ROOT / 'data'
OUTPUT = ROOT / 'output'

EXPORTS = DATA / 'exports'
INBOX = DATA / 'inbox'          # drop new exports and pasted connections pages here
OLD_TRACKER = DATA / 'tracker' / 'LinkedIn_Connections_Grouped.xlsx'
REPLY_LABELS = DATA / 'reply_labels.csv'
EXTRA_REMINDERS = DATA / 'reminders_extra.csv'
FOLLOWUPS = DATA / 'followups.csv'     # url,remind_on,draft: dates and drafted replies for single people
RESUME_CONTENT = DATA / 'resumes' / 'resume_content.toml'

WORKBOOK = OUTPUT / 'LinkedIn_Connections_Grouped.xlsx'
PREVIOUS_WORKBOOK = OUTPUT / 'LinkedIn_Outreach.xlsx'   # round 1; its statuses carry over once
CSV_DIR = OUTPUT / 'csv'
UPLOADS = OUTPUT / 'uploads'     # what you add in the app; data/ stays read only
DB_BACKUPS = OUTPUT / 'backups' / 'db'
RESUMES = OUTPUT / 'resumes'
REMINDERS = OUTPUT / 'reminders.csv'
REPORT = OUTPUT / 'report.md'
PLAYBOOK = Path(__file__).parent / 'messages' / 'playbook.toml'
JOBS = DATA / 'jobs.json'       # optional: postings you want scored and matched to people
ENRICHMENT = OUTPUT / 'enrichment.jsonl'

# Messages before this date count as "Earlier contact".
CAMPAIGN_START = dt.date.fromisoformat(os.environ.get('OUTREACH_START') or '2026-01-01')
ROUTINE_START = CAMPAIGN_START

# Sending pace (cautious choice; LinkedIn publishes no safe number)
DAILY_LIMIT = 30
FIRST_WEEK_END = ROUTINE_START + dt.timedelta(days=4)    # follow-ups may fill the whole day until then
FOLLOWUP_SLOTS_LATER = 10
FOLLOWUP_1_DAYS = 4
FOLLOWUP_2_DAYS = 5
SITTINGS = ('10:00', '14:00', '17:00')

# 10 new messages: 4 recruiters, 3 hiring managers, 2 developers, 1 founder
SEGMENTS = ('Recruiter', 'Hiring manager', 'Developer', 'Founder', 'Referral')
MIX = ('Recruiter', 'Hiring manager', 'Recruiter', 'Developer', 'Recruiter',
       'Hiring manager', 'Developer', 'Recruiter', 'Hiring manager', 'Founder')

STATUSES = ('To contact', 'Sent', 'Followed up', 'Last note sent', 'Replied', 'Checked in',
            'Applied', 'Meeting', 'Closed', 'Skip', 'In touch', 'Earlier contact')
NOT_SENT = ('To contact', 'Skip', 'In touch', 'Earlier contact')
OUTCOMES = ('Door open', 'Apply on site', 'Referral', 'Interview', 'No role now', 'Wrong person',
            'Location/permit', 'German required', 'Too junior', 'Thanks only', 'Friend', 'Read it')
POSITIVE = ('Door open', 'Apply on site', 'Referral', 'Interview')

# Companies someone told you to try, lower case. They move up the queue.
REFERRED = ()

SEARCH_GAP_SECONDS = 2      # between calls to a search API
DAILY_LOOKUPS = 20          # per provider, when the watcher runs them
STOP_AFTER_BLOCKS = 2

# Applications sent on or after this date are still worth following up as "recent".
APPLIED_RECENT = dt.date.today() - dt.timedelta(days=90)
PLAN_DAYS = 20           # working days in outreach_plan.csv (4 weeks)
BACKUPS_KEPT = 30
RESUME_PREFIX = os.environ.get('OUTREACH_RESUME_PREFIX') or 'Resume'    # files are <prefix>_<track>_<language>
WATCH_SECONDS = 60
WATCH_STATE = OUTPUT / 'watch_state.json'
