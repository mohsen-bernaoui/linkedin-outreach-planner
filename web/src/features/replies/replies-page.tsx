import { useQuery } from '@tanstack/react-query';
import { ExternalLink, MessageSquareReply } from 'lucide-react';
import { useEffect, useState } from 'react';

import { StatusBadge } from '@/components/badges';
import { CopyButton } from '@/components/copy-button';
import { OptionSelect, options } from '@/components/option-select';
import { PageHeader } from '@/components/page-header';
import { PersonLink } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { day } from '@/lib/format';

type Reply = Schema['Reply'];
type Data = Schema['Replies'];

export default function RepliesPage() {
  const replies = useQuery({ queryKey: ['replies'], queryFn: () => unwrap(api.GET('/api/replies')) });
  const waiting = replies.data?.items.filter((r) => r.waiting) ?? [];

  return (
    <>
      <PageHeader title="Replies" hint="People who answered. Send your answer, then say what came of it." />
      {replies.isError ? (
        <ErrorNote error={replies.error} retry={replies.refetch} />
      ) : !replies.data ? (
        <LoadingRows />
      ) : (
        <Tabs defaultValue="waiting">
          <TabsList>
            <TabsTrigger value="waiting">Waiting for you ({waiting.length})</TabsTrigger>
            <TabsTrigger value="all">All ({replies.data.items.length})</TabsTrigger>
          </TabsList>
          <TabsContent value="waiting">
            <List items={waiting} data={replies.data} />
          </TabsContent>
          <TabsContent value="all">
            <List items={replies.data.items} data={replies.data} />
          </TabsContent>
        </Tabs>
      )}
    </>
  );
}

function List({ items, data }: { items: Reply[]; data: Data }) {
  if (!items.length) {
    return (
      <EmptyState icon={MessageSquareReply} title="No replies waiting">
        Replies show up after you import a new LinkedIn export.
      </EmptyState>
    );
  }
  return (
    <ul className="flex flex-col divide-y rounded-lg border">
      {items.map((item) => (
        <Row key={`${item.key}-${item.started}`} item={item} data={data} />
      ))}
    </ul>
  );
}

function Row({ item, data }: { item: Reply; data: Data }) {
  const [text, setText] = useState(item.draft);
  const [answer, setAnswer] = useState('');
  useEffect(() => setText(item.draft), [item.draft]);
  const edit = useAction((body: Schema['PersonPatch']) =>
    unwrap(api.PATCH('/api/person', { params: { query: { key: item.key } }, body })),
  );
  const pick = (when: string) => {
    setAnswer(when);
    const found = data.answers.find((a) => a.when === when);
    if (found) setText(item.language === 'FR' ? found.FR : found.EN);
  };

  return (
    <li className="grid gap-4 p-4 lg:grid-cols-2">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <PersonLink id={item.key} name={item.name} />
          <StatusBadge status={item.status} />
          <span className="text-[13px] text-muted-foreground">since {day(item.started)}</span>
        </div>
        <p className="truncate text-muted-foreground">{[item.position, item.company].filter(Boolean).join(' at ')}</p>
        <blockquote className="mt-2 whitespace-pre-wrap break-words rounded-lg bg-muted px-3 py-2">{item.reply_text}</blockquote>
      </div>
      <div className="flex flex-col gap-2">
        <OptionSelect
          className="w-full"
          label="Start from a ready answer"
          value={answer}
          onChange={pick}
          items={data.answers.map((a) => ({ value: a.when, label: a.when }))}
        />
        <Textarea
          aria-label={`Your answer to ${item.name}`}
          placeholder="Your answer"
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onBlur={() => text !== item.draft && edit.mutate({ draft: text })}
        />
        <div className="flex flex-wrap items-center gap-2">
          <CopyButton text={text} variant="default" disabled={!text} />
          <Button variant="outline" asChild>
            <a href={item.url} target="_blank" rel="noreferrer">
              <ExternalLink data-icon="inline-start" />
              Open profile
            </a>
          </Button>
          <OptionSelect
            className="ml-auto"
            label="What came of it"
            value={item.outcome}
            onChange={(outcome) => edit.mutate({ outcome: outcome as Schema['PersonPatch']['outcome'] })}
            items={options(data.outcomes)}
          />
          <Button variant="ghost" onClick={() => edit.mutate({ status: 'Closed' })}>
            Close
          </Button>
        </div>
      </div>
    </li>
  );
}
