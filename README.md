# LinkedIn outreach planner

[![CI](https://github.com/mohsen-bernaoui/linkedin-outreach-planner/actions/workflows/ci.yml/badge.svg)](https://github.com/mohsen-bernaoui/linkedin-outreach-planner/actions/workflows/ci.yml)

A local web app that turns your own LinkedIn data export into a daily job-search plan: who to write to today, what to send, who answered and what to remember.

It runs on your computer. Nothing logs in to LinkedIn and nothing is sent for you: you copy the message, send it yourself and mark it sent.

![Today's list](docs/screenshots/today.png)

| People | Replies |
|---|---|
| ![People grouped and filtered](docs/screenshots/people.png) | ![Replies with ready answers](docs/screenshots/replies.png) |

The people in these screenshots are made up.

## What it does

- Reads the zip LinkedIn gives you and groups connections by job title, with keyword rules for English and French.
- Ranks who to contact and caps the daily number of messages.
- Suggests a message per kind of contact in two languages, and schedules follow-ups.
- Tracks replies, outcomes, reminders and job applications, with undo.
- Exports to Excel and CSV, and writes one-page resumes and cover letters from your own text.
- Backs up your edits every day and can restore them.

## Run it

You need Docker.

```bash
cp .env.example .env        # then set a database password
docker compose up -d --build
```

Open <http://localhost:8000>. `docker compose down` stops it and keeps your data.

To use your own data, ask LinkedIn for an export (Settings, Data privacy, Get a copy of your data) and drop the zip on **Import and data**.

### Try it with made-up people

```bash
sh tests/sample_app.sh      # a separate copy on http://localhost:8001
docker stop outreach-sample
```

## Where your data is kept

| What | Where |
|---|---|
| Your edits, history and reminders | the database (Docker volume `pgdata`) |
| LinkedIn exports and resume text | `data/`, or uploaded in the app to `output/uploads/` |
| Excel, CSV, resumes and letters | `output/` |
| Daily backup of your edits | `output/backups/db/`, the last 30 |

All of it is ignored by Git. An export contains your messages and contact details, so do not share `data/` or `output/`.

## Settings

| Variable in `.env` | Meaning |
|---|---|
| `OUTREACH_START` | Messages before this date count as earlier contact, `YYYY-MM-DD` |
| `OUTREACH_RESUME_PREFIX` | Start of the resume file names |
| `TAVILY_API_KEY`, `SERPAPI_API_KEY`, `CHOCODATA_API_KEY` | Optional, to look up missing job titles. These services receive the person's name or profile address. |

Message wording is in `src/outreach/messages/` and can also be edited in the app.

## How it is built

React 18, TypeScript and Tailwind with shadcn/ui; FastAPI, SQLAlchemy and Alembic on PostgreSQL; pandas and openpyxl for the workbook. Design notes are in [DESIGN.md](DESIGN.md) and [docs/design](docs/design).

```bash
docker compose exec db psql -U outreach -c "CREATE DATABASE outreach_test"
PW=$(grep ^POSTGRES_PASSWORD .env | cut -d= -f2)
docker compose run --rm -e TEST_DATABASE_URL="postgresql+psycopg://outreach:$PW@db/outreach_test" \
  --entrypoint python app -m pytest -q -p no:cacheprovider tests     # pipeline and API tests
sh tests/sample_app.sh
cd web && npm ci && SAMPLE="$(cd .. && pwd)/output/sample" npm test  # browser tests
```

## Limits

- One user, on one computer. There is no login, so do not expose the port.
- Grouping is keyword based and will put some titles in the wrong group.
- Job postings are not fetched from LinkedIn. The app uses the saved jobs in your export, plus any you list in `data/jobs.json`.
- Follow LinkedIn's limits and your local law on contacting people.
