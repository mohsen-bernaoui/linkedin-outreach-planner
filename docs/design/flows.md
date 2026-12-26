# How you move through it (interaction flows)

Notation: `[what you see]`, `- action → where it leads`.

## Send loop (30 times a day, so no animation)

```
Today
[sent 0 of 30, sitting timer, the next person, the message, the resume to attach]
- Copy message → stays, "Copied"
- Open profile → LinkedIn in a new tab
- Mark sent → next person, toast with Undo
- Skip today → next person, the skipped one returns tomorrow
- Don't contact → next person, toast with Undo
- LinkedIn warned me → queue paused until tomorrow

Edges
- limit reached: "That's 30. Stop for today."
- paused: why, and a Resume button
- nothing left: says so and points to People
- nothing imported yet: points to Import
- save fails: the person stays, error with Retry
- under 2 minutes since the last send: a countdown; you can still send
```

## Reply loop

```
Replies
[who answered, their message, a suggested answer in their language]
- Copy answer → stays
- Set outcome → leaves the waiting list
- Open person → side panel with the whole conversation
```

## Follow-ups

```
Follow-ups
[due now, then the next 7 days]
- Mark sent → next follow-up date is worked out
- Postpone (tomorrow, 3 days, a week) → new date
```

## Import

```
Import and data
[drop zone, last imports, what changed]
- Drop a zip or pasted page → checking → importing → what changed
- wrong file type or too large: refused with the reason
- import fails: your data stays as it was
```

## Editing anywhere

A person opens in a side panel from every list, so facts, edits, messages and history are always together.
Every save shows a toast with Undo. Nothing is deleted.
