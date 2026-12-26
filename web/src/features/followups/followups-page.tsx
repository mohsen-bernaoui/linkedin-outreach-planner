import { useQuery } from '@tanstack/react-query';
import { ChevronDown, Timer } from 'lucide-react';
import { useState } from 'react';

import { MessageCard, useSend } from '@/components/message-card';
import { PageHeader } from '@/components/page-header';
import { PersonLink } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { day, isoDay } from '@/lib/format';
import { cn } from '@/lib/utils';

type Due = Schema['Due'];
const RANGES = [
  { value: '0', label: 'Due now' },
  { value: '7', label: 'Next 7 days' },
  { value: '30', label: 'Next 30 days' },
];

export default function FollowupsPage() {
  const [days, setDays] = useState('7');
  const [open, setOpen] = useState<string | null>(null);
  const due = useQuery({
    queryKey: ['followups', days],
    queryFn: () => unwrap(api.GET('/api/followups', { params: { query: { days: Number(days) } } })),
  });

  return (
    <>
      <PageHeader title="Follow-ups" hint="People you wrote to and should write to again. Open a row, send, mark it sent.">
        <ToggleGroup type="single" variant="outline" size="sm" value={days} onValueChange={(v) => v && setDays(v)} aria-label="Period">
          {RANGES.map((range) => (
            <ToggleGroupItem key={range.value} value={range.value}>
              {range.label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </PageHeader>
      {due.isError ? (
        <ErrorNote error={due.error} retry={due.refetch} />
      ) : !due.data ? (
        <LoadingRows />
      ) : !due.data.length ? (
        <EmptyState icon={Timer} title="Nobody is due">
          A follow-up appears here a few days after you mark a message sent.
        </EmptyState>
      ) : (
        <ul className="divide-y rounded-lg border">
          {due.data.map((item) => (
            <Row key={item.key} item={item} open={open === item.key} onToggle={() => setOpen(open === item.key ? null : item.key)} />
          ))}
        </ul>
      )}
    </>
  );
}

function Row({ item, open, onToggle }: { item: Due; open: boolean; onToggle: () => void }) {
  const late = item.due < isoDay(new Date());
  return (
    <li>
      <div className="flex items-center gap-3 px-4 py-2.5">
        <div className="min-w-0 flex-1">
          <PersonLink id={item.key} name={item.name} />
          <p className="truncate text-muted-foreground">{[item.position, item.company].filter(Boolean).join(' at ')}</p>
        </div>
        <p className={cn('text-right', late ? 'font-medium text-warning' : 'text-muted-foreground')}>
          {item.kind}
          <span className="block text-[13px]">
            {late ? 'Late, was due ' : 'Due '}
            {day(item.due)}
          </span>
        </p>
        <Button variant="ghost" size="icon" onClick={onToggle} aria-expanded={open} aria-label={`Show the message for ${item.name}`}>
          <ChevronDown className={cn(open && 'rotate-180')} />
        </Button>
      </div>
      {open && <Message item={item} />}
    </li>
  );
}

function Message({ item }: { item: Due }) {
  const send = useSend(item);
  const postpone = useAction((days: number) =>
    unwrap(api.POST('/api/person/postpone', { params: { query: { key: item.key } }, body: { days } })),
  );
  return (
    <div className="border-t bg-muted/40 p-4">
      <MessageCard item={item} send={send}>
        <Button type="button" variant="ghost" onClick={() => postpone.mutate(1)}>
          Tomorrow
        </Button>
        <Button type="button" variant="ghost" onClick={() => postpone.mutate(7)}>
          Next week
        </Button>
      </MessageCard>
    </div>
  );
}
