import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useState } from 'react';

import { Button } from '@/components/ui/button';
import type { Schema } from '@/lib/api';
import { isoDay } from '@/lib/format';
import { cn } from '@/lib/utils';

const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const TITLE = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' });

export function MonthView({ items }: { items: Schema['ReminderItem'][] }) {
  const [month, setMonth] = useState(() => new Date(new Date().getFullYear(), new Date().getMonth(), 1));
  const offset = (month.getDay() + 6) % 7;
  const days = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const cells = [...Array(offset).fill(null), ...Array.from({ length: days }, (_, i) => i + 1)];
  const move = (by: number) => setMonth(new Date(month.getFullYear(), month.getMonth() + by, 1));
  const today = isoDay(new Date());

  return (
    <section aria-label="Month">
      <div className="flex items-center justify-between pb-2">
        <h2 className="font-semibold">{TITLE.format(month)}</h2>
        <div className="flex gap-1">
          <Button variant="outline" size="icon" onClick={() => move(-1)} aria-label="Previous month">
            <ChevronLeft />
          </Button>
          <Button variant="outline" size="icon" onClick={() => move(1)} aria-label="Next month">
            <ChevronRight />
          </Button>
        </div>
      </div>
      <div className="grid grid-cols-7 overflow-hidden rounded-lg border text-[13px]">
        {WEEKDAYS.map((name) => (
          <div key={name} className="border-b bg-muted px-2 py-1 font-medium">
            {name}
          </div>
        ))}
        {cells.map((number, i) => {
          const date = number && isoDay(new Date(month.getFullYear(), month.getMonth(), number));
          const due = date ? items.filter((item) => item.due === date && !item.done) : [];
          return (
            <div key={i} className="min-h-16 min-w-0 border-b border-r p-1">
              {number && <span className={cn('inline-block px-1', date === today && 'rounded bg-primary font-semibold text-primary-foreground')}>{number}</span>}
              {due.map((item) => (
                <p key={item.id} className="truncate rounded bg-accent px-1 text-accent-foreground" title={item.title}>
                  {item.title}
                </p>
              ))}
            </div>
          );
        })}
      </div>
    </section>
  );
}
