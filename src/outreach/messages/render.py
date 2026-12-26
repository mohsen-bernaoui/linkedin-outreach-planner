"""Load the templates and fill them in."""
import tomllib
from pathlib import Path

LANGUAGES = ('EN', 'FR')


def load(overrides=None):
    """'Type|LANG' -> text, with your edits from the workbook on top."""
    with open(Path(__file__).with_name('templates.toml'), 'rb') as f:
        data = tomllib.load(f)
    out = {f'{kind}|{lang}': text[lang] for kind, text in data.items() for lang in LANGUAGES}
    out.update({k: v for k, v in (overrides or {}).items() if k in out and v})
    return out


def render(templates, kind, lang, **fields):
    text = templates[f'{kind}|{lang}']
    if not fields.get('company'):
        fields['company'] = 'votre entreprise' if lang == 'FR' else 'your company'
    for key, value in fields.items():
        text = text.replace('{%s}' % key, str(value))
    return text
