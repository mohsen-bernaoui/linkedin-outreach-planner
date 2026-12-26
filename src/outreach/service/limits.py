"""The numbers you can change in Settings. They replace the defaults in config.py."""
import datetime as dt

from .. import config

FIELDS = {'daily_limit': 'DAILY_LIMIT', 'followup_slots_later': 'FOLLOWUP_SLOTS_LATER',
          'first_week_end': 'FIRST_WEEK_END', 'followup_1_days': 'FOLLOWUP_1_DAYS',
          'followup_2_days': 'FOLLOWUP_2_DAYS', 'routine_start': 'ROUTINE_START', 'mix': 'MIX'}
DATES = ('first_week_end', 'routine_start')
DEFAULTS = {name: getattr(config, attribute) for name, attribute in FIELDS.items()}


def apply(saved):
    for name, attribute in FIELDS.items():
        value = saved.get(name, DEFAULTS[name])
        if name in DATES and isinstance(value, str):
            value = dt.date.fromisoformat(value)
        setattr(config, attribute, tuple(value) if name == 'mix' else value)


def current():
    return {name: getattr(config, attribute) for name, attribute in FIELDS.items()}
