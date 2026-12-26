import { ChevronDown } from 'lucide-react';
import { useState } from 'react';

import { PriorityBadge } from '@/components/badges';
import { cn } from '@/lib/utils';
import { PersonMessage } from './person-message';
import type { ViewProps } from './use-queue';

/** A checklist: every person of today, open the one you are on. */
export function ListView({ queue }: ViewProps) {
  const [picked, setPicked] = useState<string | null>(null);
  const open = queue.some((item) => item.key === picked) ? picked : queue[0].key;

  return (
    <ol className="divide-y rounded-lg border">
      {queue.map((item, i) => (
        <li key={item.key}>
          <button
            type="button"
            className="flex w-full items-center gap-3 px-4 py-2.5 text-left hover:bg-muted"
            aria-expanded={open === item.key}
            onClick={() => setPicked(item.key)}
          >
            <span className="w-6 text-muted-foreground">{i + 1}</span>
            <span className="min-w-0 flex-1 truncate">
              <span className="font-semibold">{item.name}</span>
              <span className="text-muted-foreground"> · {item.company || item.position}</span>
            </span>
            <PriorityBadge priority={item.priority} />
            <ChevronDown className={cn('size-4 text-muted-foreground', open === item.key && 'rotate-180')} />
          </button>
          {open === item.key && (
            <div className="border-t bg-muted/40 p-4">
              <PersonMessage item={item} />
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}
