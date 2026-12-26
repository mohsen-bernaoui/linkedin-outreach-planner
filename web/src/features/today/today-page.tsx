import { CheckCheck, CirclePause } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { PageHeader } from '@/components/page-header';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { day } from '@/lib/format';
import { LOOKS, storedLook, type Look } from '@/lib/looks';
import { useToday } from '@/lib/queries';
import { DayBar } from './day-bar';
import { FocusView } from './focus-view';
import { ListView } from './list-view';
import { SplitView } from './split-view';

const VIEWS = { focus: FocusView, list: ListView, split: SplitView };

export function TodayPage() {
  const today = useToday();
  const [look, setLook] = useState<Look>(storedLook);
  const choose = (next: string) => {
    if (!next) return;
    localStorage.setItem('today-look', next);
    setLook(next as Look);
  };

  return (
    <>
      <PageHeader title="Today" hint={today.data ? <Hint today={today.data} /> : 'Your list for today.'}>
        <ToggleGroup type="single" variant="outline" size="sm" value={look} onValueChange={choose} aria-label="How to show the list">
          {LOOKS.map((entry) => (
            <ToggleGroupItem key={entry.value} value={entry.value}>
              {entry.label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </PageHeader>
      {today.isError ? (
        <ErrorNote error={today.error} retry={today.refetch} />
      ) : !today.data ? (
        <LoadingRows />
      ) : (
        <>
          <DayBar today={today.data} />
          <Queue today={today.data} look={look} />
        </>
      )}
    </>
  );
}

function Hint({ today }: { today: Schema['Today'] }) {
  if (today.date < today.routine_start) {
    return <>Your routine starts on {day(today.routine_start)}. You can already send from this list.</>;
  }
  if (today.weekend) return <>It is the weekend. The plan rests; the list is here if you want it.</>;
  return <>Copy, open the profile, paste, send, then mark it sent. Replies and follow-ups first.</>;
}

function Queue({ today, look }: { today: Schema['Today']; look: Look }) {
  const start = useAction(() => unwrap(api.POST('/api/today/resume')));
  const View = VIEWS[look];

  if (today.paused_until) {
    return (
      <EmptyState
        icon={CirclePause}
        title="Stopped for today"
        action={
          <Button variant="outline" onClick={() => start.mutate(undefined)}>
            Start again
          </Button>
        }
      >
        Sending too fast gets an account limited. Come back on {day(today.paused_until)}.
      </EmptyState>
    );
  }
  if (!today.queue.length) {
    const done = today.sent_today >= today.limit;
    return (
      <EmptyState
        icon={CheckCheck}
        title={done ? 'Done for today' : 'Nothing to send'}
        action={
          !done && (
            <Button variant="outline" asChild>
              <Link to="/data">Add a LinkedIn export</Link>
            </Button>
          )
        }
      >
        {done ? `You sent ${today.sent_today} messages. Stop here and come back tomorrow.` : 'No one is waiting for a message. Import a new export or check People.'}
      </EmptyState>
    );
  }
  return <View queue={today.queue} />;
}
