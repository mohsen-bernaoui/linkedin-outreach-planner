"""Turn messages.csv into conversations."""
import csv
import datetime as dt
from collections import Counter, defaultdict

from ..ingest.export import url_key


def when(message):
    return dt.datetime.strptime(message['DATE'][:19], '%Y-%m-%d %H:%M:%S')


def me_url(messages):
    """Your own profile URL: the most frequent sender in your inbox."""
    return Counter(url_key(m['SENDER PROFILE URL']) for m in messages).most_common(1)[0][0]


class Conversation:
    def __init__(self, cid, messages, me):
        self.id = cid
        self.messages = sorted(messages, key=lambda m: m['DATE'])
        first = self.messages[0]
        self.mine = [m for m in self.messages if url_key(m['SENDER PROFILE URL']) == me]
        self.theirs = [m for m in self.messages if url_key(m['SENDER PROFILE URL']) != me]
        self.started_by_me = bool(self.mine) and self.mine[0] is first
        self.started = when(first).date()
        if self.started_by_me:
            self.other_url = first['RECIPIENT PROFILE URLS'].split(',')[0].strip()
            self.other_name = first['TO']
        else:
            self.other_url = first['SENDER PROFILE URL']
            self.other_name = first['FROM']

    @property
    def replied(self):
        return self.started_by_me and bool(self.theirs)

    @property
    def waiting_on_me(self):
        return self.messages[-1] in self.theirs

    @property
    def last_sent(self):
        return when(self.mine[-1]).date() if self.mine else None

    def reply_text(self):
        return ' / '.join(' '.join(m['CONTENT'].split()) for m in self.theirs)


def conversations(messages):
    if not messages:
        return []
    me = me_url(messages)
    groups = defaultdict(list)
    for m in messages:
        groups[m['CONVERSATION ID']].append(m)
    return [Conversation(cid, msgs, me) for cid, msgs in groups.items()]


def reply_labels(path):
    """conversation id -> outcome, from the editable data/reply_labels.csv."""
    if not path.exists():
        return {}
    with open(path, encoding='utf-8-sig', newline='') as f:
        return {r['conversation_id']: r['outcome'] for r in csv.DictReader(f)}
