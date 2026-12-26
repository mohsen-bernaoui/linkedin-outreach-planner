"""Point every test at an empty folder with made-up people. Your files are never read by a test."""
import os
import tempfile
from pathlib import Path

ROOT = Path(tempfile.mkdtemp(prefix='outreach-test-'))
os.environ['OUTREACH_ROOT'] = str(ROOT)
