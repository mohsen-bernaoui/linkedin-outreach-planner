"""`resumes`: write the resumes, cover letters and freelance offer to output/resumes/."""
import datetime as dt

from .. import config
from . import blocks, content, render


def write(page, stem, subject, kind):
    """PDF first: the Word copy uses the size that fitted."""
    size, air = render.pdf(page, stem.with_suffix('.pdf'), subject, kind)
    render.docx(page, stem.with_suffix('.docx'), subject, kind, size, air)
    print(f'{stem.name}: one page at {size} pt')


def main():
    if not config.RESUME_CONTENT.exists():
        raise SystemExit(f'Missing {config.RESUME_CONTENT}')
    book = content.load(config.RESUME_CONTENT)
    letters = config.RESUMES / 'cover_letters'
    letters.mkdir(parents=True, exist_ok=True)
    prefix, today = config.RESUME_PREFIX, dt.date.today()
    for code in content.LANGUAGES:
        for track in content.TRACKS:
            name = f'{prefix}_{track}_{code}'
            write(blocks.resume(book, track, code), config.RESUMES / name, f'{track} resume', 'resume')
            write(blocks.letter(book, track, code, today), letters / f'{name}_letter', 'Cover letter', 'letter')
        write(blocks.offer(book, code), config.RESUMES / f'{prefix}_Freelance_offer_{code}', 'Freelance offer',
              'letter')
