"""Read data/resumes/resume_content.toml."""
import tomllib

TRACKS = ('AI', 'FullStack', 'Java')
LANGUAGES = ('EN', 'FR')


def load(path):
    with open(path, 'rb') as f:
        return tomllib.load(f)


def skill_texts(path):
    """(every skills line, every experience and project bullet) across the resumes."""
    if not path.exists():
        return '', ''
    book = load(path)
    versions = [book[t][code] for t in TRACKS for code in LANGUAGES]
    listed = ' '.join(text for v in versions for _, text in v['skills'])
    return listed, ' '.join(_words([v for k, v in version.items() if k != 'skills' and k != 'summary'])
                            for version in versions)


def _words(value):
    if isinstance(value, str):
        return value
    values = value.values() if isinstance(value, dict) else value
    return ' '.join(_words(v) for v in values) if isinstance(value, (list, dict)) else ''
