"""One engine; a session is one transaction."""
import os
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


@cache
def engine():
    url = os.environ.get('DATABASE_URL')
    if not url:
        raise SystemExit('DATABASE_URL is not set. Run this through docker compose.')
    return create_engine(url, pool_pre_ping=True)


@contextmanager
def session():
    with Session(engine(), expire_on_commit=False) as s, s.begin():
        yield s


def upgrade():
    """Create or update the tables. Safe to run on every start."""
    cfg = Config()
    cfg.set_main_option('script_location', str(Path(__file__).with_name('migrations')))
    command.upgrade(cfg, 'head')
