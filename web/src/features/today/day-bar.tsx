import { Bell, ListTodo, MessageSquareReply, Timer, TriangleAlert } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { ConfirmButton } from '@/components/confirm-button';
import { Progress } from '@/components/ui/progress';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { plural } from '@/lib/format';

const GAP_SECONDS = 120;

/** Seconds left before the next message, to keep two minutes between sends. */
function useWait(last: string | null) {
  const left = () => (last ? Math.max(0, GAP_SECONDS - Math.floor((Date.now() - new Date(last).getTime()) / 1000)) : 0);
  const [seconds, setSeconds] = useState(left);
  useEffect(() => {
    setSeconds(left());
    const timer = setInterval(() => setSeconds(left()), 1000);
    return () => clearInterval(timer);
  }, [last]); // eslint-disable-line
  return Math.min(seconds, GAP_SECONDS);
}

export function DayBar({ today }: { today: Schema['Today'] }) {
  const wait = useWait(today.last_sent_at);
  const pause = useAction(() => unwrap(api.POST('/api/today/pause')));
  const sitting = Math.min(3, Math.floor(today.sent_today / Math.ceil(today.limit / 3)) + 1);
  const tasks = [
    { count: today.replies_waiting, to: '/replies', icon: MessageSquareReply, text: plural(today.replies_waiting, 'reply', 'replies') + ' waiting' },
    { count: today.followups_due, to: '/follow-ups', icon: Timer, text: plural(today.followups_due, 'follow-up') + ' due' },
    { count: today.reminders_due, to: '/reminders', icon: Bell, text: plural(today.reminders_due, 'reminder') + ' due' },
    { count: today.todos_open, to: '/reminders', icon: ListTodo, text: plural(today.todos_open, 'to-do') + ' open' },
  ].filter((task) => task.count > 0);

  return (
    <section className="flex flex-col gap-3 pb-5" aria-label="Today at a glance">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <p className="font-semibold">
          {today.sent_today} of {today.limit} sent today
        </p>
        <Progress value={(today.sent_today / today.limit) * 100} className="h-2 w-48" aria-label="Messages sent today" />
        <p className="text-muted-foreground">Sitting {sitting} of 3</p>
        <p className="text-muted-foreground" aria-live="polite">
          {wait > 0 ? `Wait ${Math.floor(wait / 60)}:${String(wait % 60).padStart(2, '0')} before the next one` : 'Ready to send'}
        </p>
        <ConfirmButton
          size="sm"
          className="ml-auto h-auto min-h-8 whitespace-normal"
          title="Stop sending for today?"
          description="Use this when LinkedIn shows a warning or limits you. The list comes back tomorrow."
          confirm="Stop for today"
          onConfirm={() => pause.mutate(undefined)}
        >
          <TriangleAlert data-icon="inline-start" />
          LinkedIn warned me
        </ConfirmButton>
      </div>
      {tasks.length > 0 && (
        <ul className="flex flex-wrap gap-2">
          {tasks.map((task) => (
            <li key={task.text}>
              <Link to={task.to} className="inline-flex items-center gap-2 rounded-md border px-3 py-1.5 hover:bg-muted">
                <task.icon className="size-4 text-primary" />
                {task.text}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
