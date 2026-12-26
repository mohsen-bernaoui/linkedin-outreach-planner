import { useQuery } from '@tanstack/react-query';
import { ClipboardList, ExternalLink, Plus } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { OptionSelect, options } from '@/components/option-select';
import { PageHeader } from '@/components/page-header';
import { PersonLink } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Field, FieldGroup, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { day } from '@/lib/format';

type Card = Schema['Card'];
const STAGES = ['To apply', 'Applied', 'Interview', 'Offer', 'Closed'] as const;
type Stage = (typeof STAGES)[number];
const SHOWN = 12;

export default function ApplicationsPage() {
  const applications = useQuery({ queryKey: ['applications'], queryFn: () => unwrap(api.GET('/api/applications')) });
  const [adding, setAdding] = useState(false);

  return (
    <>
      <PageHeader title="Applications" hint="Where each application stands. Change the stage as things happen.">
        <Button onClick={() => setAdding(true)}>
          <Plus data-icon="inline-start" />
          Add one
        </Button>
      </PageHeader>
      {applications.isError ? (
        <ErrorNote error={applications.error} retry={applications.refetch} />
      ) : !applications.data ? (
        <LoadingRows />
      ) : !applications.data.length ? (
        <EmptyState icon={ClipboardList} title="No applications yet">
          Press "I applied" on a job, or add one here.
        </EmptyState>
      ) : (
        <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-5">
          {STAGES.map((stage) => (
            <Column key={stage} stage={stage} cards={applications.data.filter((a) => a.stage === stage)} />
          ))}
        </div>
      )}
      <AddDialog open={adding} onClose={() => setAdding(false)} />
    </>
  );
}

function Column({ stage, cards }: { stage: Stage; cards: Card[] }) {
  const [all, setAll] = useState(false);
  return (
    <section className="flex min-w-0 flex-col gap-2 border-t-2 pt-2" aria-label={stage}>
      <h2 className="px-1 font-semibold">
        {stage} <span className="font-normal text-muted-foreground">{cards.length}</span>
      </h2>
      {(all ? cards : cards.slice(0, SHOWN)).map((card) => (
        <Application key={card.id} card={card} />
      ))}
      {cards.length > SHOWN && (
        <Button variant="ghost" size="sm" onClick={() => setAll(!all)}>
          {all ? 'Show fewer' : `Show all ${cards.length}`}
        </Button>
      )}
    </section>
  );
}

function Application({ card }: { card: Card }) {
  const [notes, setNotes] = useState(card.notes);
  const [editing, setEditing] = useState(false);
  const edit = useAction((body: Schema['ApplicationPatch']) =>
    unwrap(api.PATCH('/api/applications/{application_id}', { params: { path: { application_id: card.id } }, body })),
  );
  return (
    <article className="flex min-w-0 flex-col gap-1.5 rounded-md border bg-card p-2.5">
      <p className="break-words font-semibold leading-snug">{card.title}</p>
      <p className="break-words text-muted-foreground">{card.company}</p>
      <p className="flex items-center justify-between text-[13px] text-muted-foreground">
        <span>{day(card.date)}</span>
        {card.url && (
          <a className="inline-flex items-center gap-1 underline underline-offset-4" href={card.url} target="_blank" rel="noreferrer">
            Job page <ExternalLink className="size-3" />
          </a>
        )}
      </p>
      {card.contact && (
        <p className="truncate text-[13px]">
          Ask <PersonLink id={card.contact.key} name={card.contact.name} />
          {card.contact_count > 1 && ` +${card.contact_count - 1}`}
        </p>
      )}
      {editing ? (
        <Textarea
          autoFocus
          rows={3}
          aria-label="Notes"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          onBlur={() => {
            setEditing(false);
            if (notes !== card.notes) edit.mutate({ notes });
          }}
        />
      ) : (
        <button type="button" className="break-words text-left text-[13px] text-muted-foreground underline-offset-4 hover:underline" onClick={() => setEditing(true)}>
          {card.notes || 'Add a note'}
        </button>
      )}
      <OptionSelect className="h-8 w-full" label="Stage" value={card.stage} items={options(STAGES)} onChange={(v) => edit.mutate({ stage: v as Stage })} />
    </article>
  );
}

function AddDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const empty: Schema['NewApplication'] = { company: '', title: '', url: '', stage: 'Applied' };
  const [form, setForm] = useState(empty);
  const add = useAction(async (body: typeof empty) => {
    const change = await unwrap(api.POST('/api/applications', { body }));
    setForm(empty);
    onClose();
    return change;
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    add.mutate(form);
  };
  const text = (name: 'company' | 'title' | 'url', label: string, required = true) => (
    <Field>
      <FieldLabel htmlFor={`app-${name}`}>{label}</FieldLabel>
      <Input id={`app-${name}`} type={name === 'url' ? 'url' : 'text'} required={required} value={form[name]} onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
    </Field>
  );

  return (
    <Dialog open={open} onOpenChange={(next) => !next && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add an application</DialogTitle>
          <DialogDescription>For jobs you applied to outside this app.</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit}>
          <FieldGroup className="gap-4">
            {text('company', 'Company')}
            {text('title', 'Job title')}
            {text('url', 'Link (optional)', false)}
            <Field>
              <FieldLabel htmlFor="app-stage">Stage</FieldLabel>
              <OptionSelect id="app-stage" className="w-full" label="Stage" value={form.stage ?? 'Applied'} items={options(STAGES)} onChange={(v) => setForm({ ...form, stage: v as Stage })} />
            </Field>
            <Button type="submit" disabled={add.isPending}>
              Add
            </Button>
          </FieldGroup>
        </form>
      </DialogContent>
    </Dialog>
  );
}
