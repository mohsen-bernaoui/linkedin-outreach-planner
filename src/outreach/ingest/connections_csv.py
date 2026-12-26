"""Read the Connections.csv of a LinkedIn export."""
import io
from pathlib import Path

import pandas as pd


# =============================================================================
# 1. LOADING + CLEANING
# =============================================================================

def read_linkedin_csv(path):
    """LinkedIn puts a few 'Notes:' lines above the real header. Find the header."""
    path = Path(path) if isinstance(path, str) else path     # a file, or a file inside a zip
    with path.open('r', encoding='utf-8-sig') as f:
        lines = f.readlines()
    skip = next(i for i, l in enumerate(lines) if l.startswith('First Name'))
    return pd.read_csv(io.StringIO(''.join(lines[skip:])), dtype=str, keep_default_na=False)
