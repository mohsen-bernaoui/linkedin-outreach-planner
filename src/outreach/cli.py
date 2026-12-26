"""Entry point: python -m outreach <command>."""
import importlib
import sys

COMMANDS = {
    'build': ('outreach.workbook.build', 'workbook, reminders.csv and report'),
    'enrich': ('outreach.enrich.cli', 'fill in missing company and title (needs a search API key)'),
    'resumes': ('outreach.resume.cli', 'resumes, cover letters and freelance offer'),
    'watch': ('outreach.watch', 'import new files by itself and look up titles'),
    'serve': ('outreach.api.app', 'the web app'),
    'import': ('outreach.db.cli', 'read your files into the database now'),
    'backup': ('outreach.db.backup', 'save your edits; `backup <file>` restores one'),
    'connections': ('outreach.people.cli', 'group and filter a Connections.csv'),
}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else None
    if name not in COMMANDS:
        print('usage: python -m outreach <command> [options]\n')
        for command, (_, help_text) in COMMANDS.items():
            print(f'  {command:<12} {help_text}')
        sys.exit(0 if name in (None, '-h', '--help') else 2)
    sys.argv = [f'outreach {name}', *sys.argv[2:]]
    importlib.import_module(COMMANDS[name][0]).main()
