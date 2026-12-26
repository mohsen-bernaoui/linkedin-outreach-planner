"""`import`: read your files into the database now."""
from . import importer
from .session import upgrade


def main():
    upgrade()
    importer.run()
