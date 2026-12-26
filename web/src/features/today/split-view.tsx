import { useState } from 'react';

import { cn } from '@/lib/utils';
import { PersonMessage } from './person-message';
import type { ViewProps } from './use-queue';

/** Names on the left, the selected message on the right, like an inbox. */
export function SplitView({ queue }: ViewProps) {
  const [picked, setPicked] = useState<string | null>(null);
  const item = queue.find((entry) => entry.key === picked) ?? queue[0];

  return (
    <div className="grid overflow-hidden rounded-lg border md:grid-cols-[280px_minmax(0,1fr)]">
      <ol className="max-h-56 overflow-y-auto border-b bg-muted/40 md:max-h-[70vh] md:border-b-0 md:border-r">
        {queue.map((entry) => (
          <li key={entry.key}>
            <button
              type="button"
              className={cn('block w-full border-b px-3 py-2 text-left hover:bg-muted', entry.key === item.key && 'bg-accent text-accent-foreground')}
              aria-current={entry.key === item.key}
              onClick={() => setPicked(entry.key)}
            >
              <span className="block truncate font-semibold">{entry.name}</span>
              <span className="block truncate text-[13px] text-muted-foreground">{entry.company || entry.position}</span>
            </button>
          </li>
        ))}
      </ol>
      <div className="p-4 md:p-5">
        <PersonMessage key={item.key} item={item} />
      </div>
    </div>
  );
}
