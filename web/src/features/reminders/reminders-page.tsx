import { useQuery } from '@tanstack/react-query';
import { Bell, BellRing, CalendarPlus } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { PageHeader } from '@/components/page-header';
import { PersonLink } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Field, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { day, isoDay, parseDay } from '@/lib/format';
import { cn } from '@/lib/utils';
import { MonthView } from './month-view';

type Item = Schema['ReminderItem'];

export default function RemindersPage() {
  const reminders = useQuery({ queryKey: ['reminders'], queryFn: () => unwrap(api.GET('/api/reminders')) });
  const [permission, setPermission] = useState(() => ('Notification' in window ? Notification.permission : 'denied'));
  const today = isoDay(new Date());
  const open = reminders.data?.filter((r) => !r.done) ?? [];
  const groups = [
    { title: 'Late', items: open.filter((r) => r.due && r.due < today) },
    { title: 'Today', items: open.filter((r) => r.due === today) },
    { title: 'Coming', items: open.filter((r) => r.due && r.due > today) },
    { title: 'To-do, no date', items: open.filter((r) => !r.due) },
    { title: 'Done', items: reminders.data?.filter((r) => r.done).slice(0, 20) ?? [] },
  ];

  return (
    <>
      <PageHeader title="Reminders" hint="Your dates and to-dos. Add the calendar file to your phone or PC so you are warned when this app is closed.">
        {permission === 'default' && (
          <Button variant="outline" onClick={async () => setPermission(await Notification.requestPermission())}>
            <BellRing data-icon="inline-start" />
            Turn on notifications
          </Button>
        )}
        <Button variant="outline" asChild>
          <a href="/api/reminders/calendar.ics">
            <CalendarPlus data-icon="inline-start" />
            Calendar file
          </a>
        </Button>
        <Button variant="ghost" asChild>
          <a href="/api/reminders/calendar.csv">CSV for Google Calendar</a>
        </Button>
      </PageHeader>
      <Add />
      {reminders.isError ? (
        <ErrorNote error={reminders.error} retry={reminders.refetch} />
      ) : !reminders.data ? (
        <LoadingRows />
      ) : (
        <div className="grid gap-8 xl:grid-cols-2">
          <div className="flex min-w-0 flex-col gap-5">
            {!open.length && (
              <EmptyState icon={Bell} title="Nothing to remember">
                Add a date above, or set "Remind me on" on a person.
              </EmptyState>
            )}
            {groups
              .filter((group) => group.items.length)
              .map((group) => (
                <section key={group.title}>
                  <h2 className={cn('pb-1 font-semibold', group.title === 'Late' && 'text-warning')}>{group.title}</h2>
                  <ul className="divide-y rounded-lg border">
                    {group.items.map((item) => (
                      <Row key={item.id} item={item} />
                    ))}
                  </ul>
                </section>
              ))}
          </div>
          <MonthView items={reminders.data} />
        </div>
      )}
    </>
  );
}

function Add() {
  const [title, setTitle] = useState('');
  const [due, setDue] = useState('');
  const add = useAction(async (body: Schema['NewReminder']) => {
    const change = await unwrap(api.POST('/api/reminders', { body }));
    setTitle('');
    setDue('');
    return change;
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (title.trim()) add.mutate({ title: title.trim(), due: due || null, notes: '' });
  };
  return (
    <form onSubmit={submit} className="flex flex-wrap items-end gap-3 pb-6">
      <Field className="min-w-52 flex-1">
        <FieldLabel htmlFor="reminder-title">New reminder or to-do</FieldLabel>
        <Input id="reminder-title" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} />
      </Field>
      <Field className="w-44">
        <FieldLabel htmlFor="reminder-due">Date (optional)</FieldLabel>
        <Input id="reminder-due" type="date" value={due} onChange={(e) => setDue(e.target.value)} />
      </Field>
      <Button type="submit" disabled={!title.trim() || add.isPending}>
        Add
      </Button>
    </form>
  );
}

function Row({ item }: { item: Item }) {
  const edit = useAction((body: Schema['ReminderPatch']) =>
    unwrap(api.PATCH('/api/reminders/{reminder_id}', { params: { path: { reminder_id: item.id } }, body })),
  );
  const later = (days: number) => {
    const from = item.due && item.due > isoDay(new Date()) ? parseDay(item.due) : new Date();
    from.setDate(from.getDate() + days);
    edit.mutate({ due: isoDay(from) });
  };

  return (
    <li className="flex items-start gap-3 px-3 py-2.5">
      <Checkbox
        className="mt-1"
        checked={item.done}
        onCheckedChange={(on) => edit.mutate({ done: on === true })}
        aria-label={`Done: ${item.title}`}
      />
      <div className="min-w-0 flex-1">
        <p className={cn('break-words', item.done && 'text-muted-foreground line-through')}>{item.title}</p>
        {item.notes && <p className="break-words text-[13px] text-muted-foreground">{item.notes}</p>}
        <p className="flex flex-wrap gap-2 text-[13px] text-muted-foreground">
          {item.due && <span>{day(item.due)}</span>}
          {item.person_key && item.person_name && <PersonLink id={item.person_key} name={item.person_name} />}
        </p>
      </div>
      {!item.done && (
        <div className="flex shrink-0 gap-1">
          <Button variant="ghost" size="sm" onClick={() => later(1)}>
            +1 day
          </Button>
          <Button variant="ghost" size="sm" onClick={() => later(7)}>
            +1 week
          </Button>
        </div>
      )}
    </li>
  );
}
