"""Slow jobs (import, title lookups, documents) run in the background, one of each at a time."""
import datetime as dt
import threading
import traceback

from .actions import Conflict

_tasks = {}
_lock = threading.Lock()


def status():
    with _lock:
        return [dict(t, log=t['log'][-8:]) for t in _tasks.values()]


def start(name, job):
    """job(say) runs in a thread; say(text) adds a line you can see."""
    with _lock:
        if _tasks.get(name, {}).get('state') == 'running':
            raise Conflict('That is already running.')
        task = _tasks[name] = {'name': name, 'state': 'running', 'started': dt.datetime.now(), 'log': []}

    def run():
        try:
            job(lambda text: task['log'].append(str(text)))
            task['state'] = 'done'
        except (Exception, SystemExit) as exc:
            traceback.print_exc()
            task['log'].append(str(exc))
            task['state'] = 'failed'

    threading.Thread(target=run, daemon=True).start()
    return task
