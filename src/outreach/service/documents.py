"""Resumes, cover letters and offers. Your edited text is kept in the database; data/ stays read only."""
import datetime as dt
import re
import tempfile
import tomllib
from pathlib import Path

from .. import config
from ..db import store
from ..resume import blocks, content, render
from ..resume.cli import write

PLACEHOLDERS = {'company': ('[company]', '[entreprise]'), 'city': ('[city, country]', '[ville, pays]'),
                'role': ('[role]', '[poste]'), 'reason': ('[why this company]', '[ce qui vous attire]')}


def source(s):
    """(TOML text, whether it is your edited copy)."""
    mine = store.setting(s, 'resume_content')
    if mine:
        return mine, True
    if not config.RESUME_CONTENT.exists():
        raise ValueError(f'Missing {config.RESUME_CONTENT}')
    return config.RESUME_CONTENT.read_text(encoding='utf-8'), False


def files():
    if not config.RESUMES.exists():
        return []
    out = []
    for path in sorted(config.RESUMES.rglob('*')):
        if path.suffix not in ('.pdf', '.docx') or not path.is_file():
            continue
        name = path.relative_to(config.RESUMES).as_posix()
        kind = ('Your cover letters' if name.startswith('custom/') else 'Cover letters' if '/' in name
                else 'Freelance offer' if 'Freelance' in name else 'Resumes')
        out.append({'name': name, 'kind': kind, 'updated': dt.datetime.fromtimestamp(path.stat().st_mtime)})
    return out


def path_of(name):
    """A file under output/resumes/, never outside it."""
    path = (config.RESUMES / name).resolve()
    if not path.is_relative_to(config.RESUMES.resolve()) or not path.is_file():
        raise FileNotFoundError(name)
    return path


def pages(book):
    """Every document as (blocks, path without suffix, subject, kind)."""
    letters, prefix, today = config.RESUMES / 'cover_letters', config.RESUME_PREFIX, dt.date.today()
    for code in content.LANGUAGES:
        for track in content.TRACKS:
            name = f'{prefix}_{track}_{code}'
            yield blocks.resume(book, track, code), config.RESUMES / name, f'{track} resume', 'resume'
            yield blocks.letter(book, track, code, today), letters / f'{name}_letter', 'Cover letter', 'letter'
        yield (blocks.offer(book, code), config.RESUMES / f'{prefix}_Freelance_offer_{code}', 'Freelance offer',
               'letter')


def check(text):
    """Raise ValueError with the reason if a document could not be made from this text."""
    try:
        book = tomllib.loads(text)
        with tempfile.TemporaryDirectory() as folder:
            for page, stem, subject, kind in pages(book):
                render.pdf(page, Path(folder) / f'{stem.name}.pdf', subject, kind)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f'The text is not valid: {exc}') from exc
    except KeyError as exc:
        raise ValueError(f'Something is missing: {exc}') from exc


def regenerate(s, say=print):
    book = tomllib.loads(source(s)[0])
    (config.RESUMES / 'cover_letters').mkdir(parents=True, exist_ok=True)
    for page, stem, subject, kind in pages(book):
        write(page, stem, subject, kind)
        say(stem.name)


def fill(text, values):
    for name, marks in PLACEHOLDERS.items():
        for mark in marks:
            text = text.replace(mark, values[name]) if values[name] else text
    return text


def cover_letter(s, track, language, values):
    """A filled-in letter, saved under its own name. Returns the file name without suffix."""
    book = tomllib.loads(source(s)[0])
    page = [(kind, tuple(fill(v, values) for v in value) if isinstance(value, tuple) else fill(value, values))
            for kind, value in blocks.letter(book, track, language, dt.date.today())]
    company = re.sub(r'[^A-Za-z0-9]+', '_', values['company']).strip('_')[:40] or 'company'
    stem = config.RESUMES / 'custom' / f'{config.RESUME_PREFIX}_{track}_{language}_letter_{company}'
    stem.parent.mkdir(parents=True, exist_ok=True)
    write(page, stem, 'Cover letter', 'letter')
    return f'custom/{stem.name}'
