import { useQuery } from '@tanstack/react-query';
import { ExternalLink, Undo2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import { PriorityBadge, StatusBadge } from '@/components/badges';
import { MessageCard, useSend } from '@/components/message-card';
import { OptionSelect, options } from '@/components/option-select';
import { PersonLink, useOpenPerson } from '@/components/person-link';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Field, FieldDescription, FieldGroup, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { day, dayTime } from '@/lib/format';
import { cn } from '@/lib/utils';

type Detail = Schema['PersonDetail'];
type Patch = Schema['PersonPatch'];

export function PersonPanel() {
  const [params] = useSearchParams();
  const key = params.get('person');
  const open = useOpenPerson();
  const detail = useQuery({
    queryKey: ['person', key],
    queryFn: () => unwrap(api.GET('/api/person', { params: { query: { key: key! } } })),
    enabled: !!key,
  });

  return (
    <Sheet open={!!key} onOpenChange={(next) => !next && open(null)}>
      <SheetContent className="flex w-full flex-col gap-4 overflow-y-auto sm:max-w-2xl">
        {detail.data ? (
          <Body key={detail.data.person.key} detail={detail.data} />
        ) : (
          <>
            <SheetHeader>
              <SheetTitle>Person</SheetTitle>
              <SheetDescription>{detail.isError ? 'Not found' : 'Loading'}</SheetDescription>
            </SheetHeader>
            {detail.isError ? <ErrorNote error={detail.error} /> : <LoadingRows />}
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}

function Body({ detail }: { detail: Detail }) {
  const p = detail.person;
  return (
    <>
      <SheetHeader className="text-left">
        <SheetTitle className="break-words text-[22px]">{p.name}</SheetTitle>
        <SheetDescription className="break-words">
          {[p.position, p.company].filter(Boolean).join(' at ') || detail.headline || 'No title yet'}
          {detail.location && ` · ${detail.location}`}
        </SheetDescription>
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <StatusBadge status={p.status} />
          <PriorityBadge priority={p.priority} />
          <span className="text-muted-foreground">{p.role}</span>
          <a className="ml-auto inline-flex items-center gap-1 underline underline-offset-4" href={p.url} target="_blank" rel="noreferrer">
            LinkedIn profile <ExternalLink className="size-3.5" />
          </a>
        </div>
        {detail.why_first && <p className="text-[13px] text-primary">{detail.why_first}</p>}
      </SheetHeader>

      <Tabs defaultValue={detail.preview ? 'message' : 'details'}>
        <TabsList>
          <TabsTrigger value="message">Message</TabsTrigger>
          <TabsTrigger value="details">Edit</TabsTrigger>
          <TabsTrigger value="talk">Conversation</TabsTrigger>
          <TabsTrigger value="history">History</TabsTrigger>
        </TabsList>
        <TabsContent value="message" className="pt-3">
          <Next detail={detail} />
        </TabsContent>
        <TabsContent value="details" className="pt-3">
          <Edit detail={detail} />
        </TabsContent>
        <TabsContent value="talk" className="pt-3">
          <Threads detail={detail} />
        </TabsContent>
        <TabsContent value="history" className="pt-3">
          <History detail={detail} />
        </TabsContent>
      </Tabs>

      {detail.colleagues.length > 0 && (
        <section className="border-t pt-3">
          <h3 className="pb-1 font-semibold">Others you know at {p.company}</h3>
          <ul className="flex flex-col gap-1">
            {detail.colleagues.map((other) => (
              <li key={other.key} className="flex items-center justify-between gap-2">
                <PersonLink id={other.key} name={other.name} />
                <span className="truncate text-muted-foreground">{other.position}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

function Next({ detail }: { detail: Detail }) {
  if (!detail.preview) {
    return <p className="text-muted-foreground">No message is planned for this person. You can change the status under Edit.</p>;
  }
  return <Planned detail={detail} preview={detail.preview} />;
}

function Planned({ detail, preview }: { detail: Detail; preview: NonNullable<Detail['preview']> }) {
  const p = detail.person;
  const item = { key: p.key, url: p.url, kind: preview.kind, message: preview.message, resume_file: preview.resume_file };
  const send = useSend(item);
  return (
    <div className="flex flex-col gap-3">
      <p className="text-muted-foreground">
        {preview.kind}
        {preview.due && `, due ${day(preview.due)}`}. Language: {p.language}.
      </p>
      <MessageCard item={item} send={send} />
    </div>
  );
}

function useEdit(key: string) {
  return useAction((body: Patch) => unwrap(api.PATCH('/api/person', { params: { query: { key } }, body })));
}

/** Text that saves when you leave the field. */
function TextField({
  id,
  label,
  value,
  onSave,
  rows,
  hint,
  type,
}: {
  id: string;
  label: string;
  value: string;
  onSave: (value: string) => void;
  rows?: number;
  hint?: string;
  type?: string;
}) {
  const [text, setText] = useState(value);
  useEffect(() => setText(value), [value]);
  const save = () => text !== value && onSave(text);
  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      {rows ? (
        <Textarea id={id} rows={rows} value={text} onChange={(e) => setText(e.target.value)} onBlur={save} />
      ) : (
        <Input id={id} type={type} value={text} onChange={(e) => setText(e.target.value)} onBlur={save} />
      )}
      {hint && <FieldDescription>{hint}</FieldDescription>}
    </Field>
  );
}

function Edit({ detail }: { detail: Detail }) {
  const p = detail.person;
  const edit = useEdit(p.key);
  const facets = useQuery({ queryKey: ['facets'], queryFn: () => unwrap(api.GET('/api/people/facets')) });
  const set = (body: Patch) => edit.mutate(body);
  const select = (id: string, label: string, value: string, items: string[], field: keyof Patch, any?: string) => (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <OptionSelect
        id={id}
        className="w-full"
        label={label}
        any={any}
        value={value}
        items={options(items)}
        onChange={(next) => set({ [field]: next })}
      />
    </Field>
  );

  return (
    <FieldGroup className="gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        {select('status', 'Status', p.status, facets.data?.statuses ?? [p.status], 'status')}
        {select('outcome', 'What they answered', p.outcome, facets.data?.outcomes ?? [], 'outcome', 'No answer yet')}
        {select('lang', 'Language', p.language, ['EN', 'FR'], 'lang')}
        {select('priority', 'Priority', p.priority, ['A', 'B', 'C'], 'group_priority')}
        {select('group', 'Job group', p.group, facets.data?.groups.map((g) => g.value) ?? [p.group], 'group')}
        <TextField id="remind" type="date" label="Remind me on" value={p.remind ?? ''} onSave={(v) => set({ remind: v || null })} />
        <TextField id="company" label="Company" value={p.company} onSave={(v) => set({ company: v })} />
        <TextField id="position" label="Position" value={p.position} onSave={(v) => set({ position: v })} />
      </div>
      <TextField id="notes" label="Notes" rows={3} value={detail.notes} onSave={(v) => set({ notes: v })} />
      <TextField id="draft" label="Your prepared reply" rows={3} value={detail.draft} onSave={(v) => set({ draft: v })} />
      <div className="grid gap-4 sm:grid-cols-3">
        <TextField id="skill1" label="First skill to mention" value={detail.skill1} onSave={(v) => set({ skill1: v })} />
        <TextField id="skill2" label="Second skill" value={detail.skill2} onSave={(v) => set({ skill2: v })} />
        <TextField id="project" label="Project" value={detail.project} onSave={(v) => set({ project: v })} />
      </div>
      <TextField id="resume_sent" label="Resume you sent" value={detail.resume_sent} onSave={(v) => set({ resume_sent: v })} />
      <p className="text-[13px] text-muted-foreground">Changes save when you leave a field. Every change can be undone.</p>
    </FieldGroup>
  );
}

function Threads({ detail }: { detail: Detail }) {
  if (!detail.threads.length) return <p className="text-muted-foreground">No messages in your last export.</p>;
  return (
    <div className="flex flex-col gap-4">
      {detail.threads.map((thread) => (
        <ol key={thread.id} className="flex flex-col gap-2 border-t pt-3 first:border-0 first:pt-0">
          {thread.lines.map((line, i) => (
            <li
              key={i}
              className={cn('max-w-[85%] rounded-lg px-3 py-2', line.mine ? 'self-end bg-accent text-accent-foreground' : 'self-start bg-muted')}
            >
              <p className="whitespace-pre-wrap break-words">{line.content || '(no text)'}</p>
              <p className="pt-1 text-[13px] text-muted-foreground">
                {line.mine ? 'You' : line.sender}, {dayTime(line.sent_at)}
              </p>
            </li>
          ))}
        </ol>
      ))}
    </div>
  );
}

function History({ detail }: { detail: Detail }) {
  const undo = useAction((id: number) =>
    unwrap(api.POST('/api/activities/{activity_id}/undo', { params: { path: { activity_id: id } } })).then(() => []),
  );
  const newest = detail.history.find((h) => !h.undone)?.id;
  if (!detail.history.length) return <p className="text-muted-foreground">Nothing changed yet.</p>;
  return (
    <ul className="flex flex-col gap-2">
      {detail.history.map((item) => (
        <li key={item.id} className="flex items-center justify-between gap-3">
          <span className={cn(item.undone && 'text-muted-foreground line-through')}>
            {item.label}
            <span className="block text-[13px] text-muted-foreground">{dayTime(item.at)}</span>
          </span>
          {item.id === newest && (
            <Button variant="outline" size="sm" onClick={() => undo.mutate(item.id)}>
              <Undo2 data-icon="inline-start" />
              Undo
            </Button>
          )}
        </li>
      ))}
    </ul>
  );
}
