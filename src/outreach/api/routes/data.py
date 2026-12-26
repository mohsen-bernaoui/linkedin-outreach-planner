"""Import, your CSVs, missing titles, downloads and backups."""
import datetime as dt
import io
import os
import re
import zipfile
from typing import Literal

from fastapi import APIRouter, Query, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import Text, cast, func, select

from ... import config
from ...db import backup, importer
from ...db.models import ExportRow, ExportTable, Import
from ...db.session import session
from ...enrich import cli as enrich
from ...enrich.providers import PROVIDERS
from ...service import actions, state, tasks
from ...workbook import build
from ..schemas import Local, Person, Task, person

router = APIRouter(tags=['data'])

MAX_UPLOAD = 200 * 1024 * 1024


class Difference(BaseModel):
    key: str
    name: str
    was: str = ''
    now: str = ''


class Past(BaseModel):
    at: Local
    export_date: dt.date
    people: int
    new_people: int
    new_names: list[Difference]
    job_changes: list[Difference]
    new_replies: list[Difference]


class Provider(BaseModel):
    name: str
    ready: bool
    needs: str


class Overview(BaseModel):
    export_date: str
    people: int
    missing_titles: int
    imports: list[Past]
    providers: list[Provider]
    workbook_made: Local | None
    backups: list[str]


class Table(BaseModel):
    name: str
    source: str
    date: dt.date
    rows: int


class Rows(BaseModel):
    header: list[str]
    rows: list[list[str]]
    total: int


class Missing(BaseModel):
    total: int
    items: list[Person]


class Pasted(BaseModel):
    text: str = Field(min_length=20, max_length=2_000_000)


class Lookup(BaseModel):
    provider: Literal[tuple(PROVIDERS)]
    limit: int = Field(10, ge=1, le=50)


def _missing():
    return [p for p in state.current().people if p['group'] and not p['position']]


@router.get('/tasks')
def running() -> list[Task]:
    return [Task(**t) for t in tasks.status()]


@router.get('/data')
def overview() -> Overview:
    current = state.current()
    with session() as s:
        imports = [Past(at=i.at, export_date=i.export_date, people=i.summary.get('people', 0),
                        new_people=i.summary.get('new_people', 0), new_names=i.summary.get('new_names', []),
                        job_changes=i.summary.get('job_changes', []), new_replies=i.summary.get('new_replies', []))
                   for i in s.scalars(select(Import).order_by(Import.id.desc()).limit(5))]
    providers = [Provider(name=n, ready=bool(os.environ.get(p.KEY)),
                          needs=p.KEY) for n, p in PROVIDERS.items()]
    made = (dt.datetime.fromtimestamp(config.WORKBOOK.stat().st_mtime) if config.WORKBOOK.exists() else None)
    saved = sorted((p.name for p in config.DB_BACKUPS.glob('*.json')), reverse=True) if config.DB_BACKUPS.exists() \
        else []
    return Overview(export_date=current.summary.get('export_date') or '', people=len(current.people),
                    missing_titles=len(_missing()), imports=imports, providers=providers, workbook_made=made,
                    backups=saved[:10])


def _import(label):
    return Task(**tasks.start(label, importer.run))


@router.post('/data/import')
def run_import() -> Task:
    return _import('import')


@router.post('/data/upload')
def upload(file: UploadFile) -> Task:
    """A LinkedIn export zip, or a text file of your connections page."""
    name = re.sub(r'[^A-Za-z0-9._ -]+', '_', (file.filename or '').replace('\\', '/').rsplit('/', 1)[-1]).lstrip('.')
    suffix = name[name.rfind('.'):].lower() if '.' in name else ''
    if suffix not in ('.zip', '.txt'):
        raise ValueError('Choose the .zip from LinkedIn, or a .txt copy of your connections page.')
    data = file.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise ValueError('That file is larger than 200 MB.')
    if suffix == '.zip':
        if not zipfile.is_zipfile(io.BytesIO(data)):
            raise ValueError('That is not a zip file.')
        if not any(n.lower().endswith('.csv') for n in zipfile.ZipFile(io.BytesIO(data)).namelist()):
            raise ValueError('There is no CSV in that zip, so it is not a LinkedIn export.')
    config.UPLOADS.mkdir(parents=True, exist_ok=True)
    (config.UPLOADS / name).write_bytes(data)
    return _import('import')


@router.post('/data/paste')
def paste(body: Pasted) -> Task:
    from ...ingest.connections_page import parse
    if not parse(body.text):
        raise ValueError('No connections found. Copy the list that shows "Connected on" lines.')
    config.UPLOADS.mkdir(parents=True, exist_ok=True)
    (config.UPLOADS / f'pasted {dt.datetime.now():%Y-%m-%d %H%M%S}.txt').write_text(body.text, encoding='utf-8')
    return _import('import')


@router.get('/data/tables')
def tables() -> list[Table]:
    with session() as s:
        return [Table(name=t.name, source=t.source, date=t.date, rows=t.size)
                for t in s.scalars(select(ExportTable).order_by(func.lower(ExportTable.name)))]


@router.get('/data/table')
def table(name: str, q: str = '', page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200)) -> Rows:
    with session() as s:
        found = s.get(ExportTable, name)
        if found is None:
            raise actions.NotFound('No such table.')
        where = [ExportRow.table_name == name]
        if q:
            where.append(func.lower(cast(ExportRow.cells, Text)).contains(q.lower(), autoescape=True))
        total = s.scalar(select(func.count()).select_from(ExportRow).where(*where))
        rows = s.scalars(select(ExportRow.cells).where(*where).order_by(ExportRow.id)
                         .offset((page - 1) * size).limit(size))
        return Rows(header=found.header, rows=[[str(c)[:500] for c in r] for r in rows], total=total)


@router.get('/data/missing-titles')
def missing(page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200)) -> Missing:
    found = _missing()
    return Missing(total=len(found), items=[person(p) for p in found[(page - 1) * size:page * size]])


@router.post('/data/find-titles')
def find_titles(body: Lookup) -> Task:
    """Sends those people's names or profile links to the chosen service."""
    provider = PROVIDERS[body.provider]
    if not os.environ.get(provider.KEY):
        raise ValueError(f'Add {provider.KEY} to the .env file and restart first.')

    def job(say):
        saved, without = enrich.look_up(body.provider, body.limit, say)
        say(f'{saved} found, {without} without data.')
        if saved:
            importer.run(say)

    return Task(**tasks.start('find titles', job))


@router.post('/data/export')
def export() -> Task:
    """The Excel workbook, CSV files, reminders and report, with your edits."""
    def job(say):
        say('Building the workbook...')
        build.main()

    return Task(**tasks.start('excel and csv', job))


@router.get('/data/download/workbook', response_class=FileResponse)
def workbook():
    if not config.WORKBOOK.exists():
        raise actions.NotFound('Make the Excel file first.')
    return FileResponse(config.WORKBOOK, filename=config.WORKBOOK.name)


@router.get('/data/download/csv', response_class=Response)
def csv_zip():
    if not config.CSV_DIR.exists():
        raise actions.NotFound('Make the CSV files first.')
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(config.CSV_DIR.rglob('*.csv')):
            archive.write(path, path.relative_to(config.CSV_DIR))
    return Response(out.getvalue(), media_type='application/zip',
                    headers={'Content-Disposition': 'attachment; filename="outreach-csv.zip"'})


@router.post('/data/backup')
def make_backup() -> str:
    return backup.save().name
