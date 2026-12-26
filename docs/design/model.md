# What the app knows (domain, needs, conceptual model)

## The job to do

"When I sit down, tell me who to write to, what to send and what is waiting, so I get a developer job
without tripping LinkedIn's limits or losing track of anyone."

Needs, most important first:

1. Know what to do today without thinking.
2. Send fast and safely: copy, open, mark, next. Never more than the daily limit.
3. Never lose a reply or a follow-up.
4. Never lose what I typed when new LinkedIn data arrives.
5. See what works, so I can change it.

## Objects

| Object | What it is | Where it comes from | You can |
|---|---|---|---|
| Person | a LinkedIn contact | export, pasted page, lookups | change status, notes, group, priority, language, dates |
| Conversation | messages with one person | export | read, answer by copying |
| Company | everyone and everything with the same company name | worked out, not stored | open |
| Job | a posting found or saved | your export, data/jobs.json | mark applied, make a cover letter |
| Application | your try at one company | export, or you | move stage, note |
| Template | a message for one kind of person in one language | code, or your edit | edit, reset, preview |
| Reminder | something to do on a date | you, or a person's "remind on" | add, snooze, finish |
| Document | a resume, letter or offer | generated | download, regenerate |
| Activity | one change you made | the app | undo |
| Import | one read of new LinkedIn data | you or the watcher | see what changed |

Facts and edits are kept apart. A new import replaces facts and never touches edits.

## Person states

`To contact` → `Sent` → `Followed up` → `Last note sent`. A reply moves to `Replied`, then `Checked in`,
`Applied`, `Meeting` or `Closed`. `Skip` means do not contact. `In touch` and `Earlier contact` are people you
already talked to; no job message goes to them.

The next action and its date are never stored. They are worked out from status, date and outcome
(`people/status.py`), the same rule the workbook used.

## Words

| Use | Not |
|---|---|
| Person | lead, prospect, contact record |
| Mark sent | complete, done |
| Skip today | dismiss |
| Don't contact (status Skip) | delete, block, archive |
| Follow-up | nudge, chaser |
| Reply | response |
| Job | opportunity, posting |
| Group, Priority A/B/C | segment, tier, score |
| Import | sync |

## Not live enough to work

Product strategy (one user, one goal) and user research (the message history is the evidence).
