import { Check, ExternalLink, FileDown } from 'lucide-react';
import { useEffect, useId, useState, type ReactNode } from 'react';

import { copyText } from '@/components/copy-button';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { api, fileUrl, unwrap } from '@/lib/api';
import { useAction } from '@/lib/actions';

export type Sendable = { key: string; kind: string; message: string; url: string; resume_file: string };

/** Everything needed to send one message by hand, and the state of the text you are about to copy. */
export function useSend(item: Sendable, onSent?: () => void) {
  const [text, setText] = useState(item.message);
  const [attached, setAttached] = useState(false);
  useEffect(() => {
    setText(item.message);
    setAttached(false);
  }, [item.key, item.message]);

  const send = useAction(async () => {
    const change = await unwrap(
      api.POST('/api/person/sent', {
        params: { query: { key: item.key } },
        body: { kind: item.kind, message: text, attached },
      }),
    );
    onSent?.();
    return change;
  });

  return {
    text,
    setText,
    attached,
    setAttached,
    copy: () => copyText(text),
    open: () => window.open(item.url, '_blank', 'noopener,noreferrer'),
    markSent: () => !send.isPending && send.mutate(undefined),
    sending: send.isPending,
  };
}

/** The message, the three steps to send it, and whatever else the page adds. */
export function MessageCard({ item, send, children }: { item: Sendable; send: ReturnType<typeof useSend>; children?: ReactNode }) {
  const id = useId();
  const words = send.text.trim() ? send.text.trim().split(/\s+/).length : 0;

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <Label htmlFor={`${id}-text`} className="sr-only">
          Message
        </Label>
        <Textarea
          id={`${id}-text`}
          value={send.text}
          onChange={(event) => send.setText(event.target.value)}
          rows={5}
          className="resize-y text-[15px] leading-relaxed"
        />
        <span className="text-[13px] text-muted-foreground">{words} words. You can edit before copying.</span>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button type="button" onClick={send.copy}>
          1. Copy message
        </Button>
        <Button type="button" variant="outline" onClick={send.open}>
          <ExternalLink data-icon="inline-start" />
          2. Open profile
        </Button>
        <Button type="button" variant="outline" onClick={send.markSent} disabled={send.sending}>
          <Check data-icon="inline-start" />
          3. Mark sent
        </Button>
        {children}
      </div>

      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-[13px]">
        <a className="inline-flex items-center gap-1 underline underline-offset-4" href={fileUrl(item.resume_file)}>
          <FileDown className="size-4" />
          {item.resume_file}
        </a>
        <span className="flex items-center gap-2">
          <Checkbox id={`${id}-cv`} checked={send.attached} onCheckedChange={(on) => send.setAttached(on === true)} />
          <Label htmlFor={`${id}-cv`} className="text-[13px] font-normal">
            I attached this resume
          </Label>
        </span>
      </div>
    </div>
  );
}
