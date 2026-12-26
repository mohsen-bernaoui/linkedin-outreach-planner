import { Ban, SkipForward } from 'lucide-react';
import { useEffect } from 'react';

import { PriorityBadge } from '@/components/badges';
import { MessageCard, useSend } from '@/components/message-card';
import { PersonLink } from '@/components/person-link';
import { Button } from '@/components/ui/button';
import type { Message } from '@/lib/api';
import { useLeave } from './use-queue';

/** One person of today's list with their message. `keys` adds the keyboard shortcuts. */
export function PersonMessage({ item, keys }: { item: Message; keys?: boolean }) {
  const send = useSend(item);
  const leave = useLeave();

  useEffect(() => {
    if (!keys) return;
    const onKey = (event: KeyboardEvent) => {
      const typing = (event.target as HTMLElement).closest('input, textarea, button, [role="dialog"], [role="combobox"]');
      if (typing || event.ctrlKey || event.metaKey || event.altKey) return;
      const run = { c: send.copy, o: send.open, s: () => leave.skip(item.key), Enter: send.markSent }[event.key];
      if (run) {
        event.preventDefault();
        run();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  return (
    <article className="flex flex-col gap-3">
      <header>
        <div className="flex min-w-0 flex-wrap items-center gap-2">
          <PersonLink id={item.key} name={item.name} className="text-[18px]" />
          <PriorityBadge priority={item.priority} />
          <span className="text-muted-foreground">{item.role}</span>
        </div>
        <p className="break-words text-muted-foreground">
          {[item.position, item.company].filter(Boolean).join(' at ') || 'No title'} · {item.language}, {item.action}
        </p>
        {item.why && <p className="text-[13px] text-primary">{item.why}</p>}
      </header>
      <MessageCard item={item} send={send}>
        <Button type="button" variant="ghost" onClick={() => leave.skip(item.key)}>
          <SkipForward data-icon="inline-start" />
          Skip today
        </Button>
        <Button type="button" variant="ghost" onClick={() => leave.block(item.key)}>
          <Ban data-icon="inline-start" />
          Don't contact
        </Button>
      </MessageCard>
      {keys && (
        <p className="hidden text-[13px] text-muted-foreground md:block">
          Keys: C copy, O open profile, Enter mark sent, S skip.
        </p>
      )}
    </article>
  );
}
