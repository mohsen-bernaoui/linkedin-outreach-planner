import { Upload } from 'lucide-react';
import { useState, type DragEvent } from 'react';

import { PersonLink } from '@/components/person-link';
import { Button } from '@/components/ui/button';
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field';
import { Spinner } from '@/components/ui/spinner';
import { Textarea } from '@/components/ui/textarea';
import { api, unwrap, uploadExport, type Schema } from '@/lib/api';
import { day, dayTime } from '@/lib/format';
import { useStartTask, useTasks } from '@/lib/tasks';
import { cn } from '@/lib/utils';

export function ImportSection({ overview }: { overview: Schema['Overview'] }) {
  const upload = useStartTask(uploadExport);
  const paste = useStartTask((text: string) => unwrap(api.POST('/api/data/paste', { body: { text } })));
  const again = useStartTask(() => unwrap(api.POST('/api/data/import')));
  const busy = useTasks().some((t) => t.name === 'import' && t.state === 'running');
  const [text, setText] = useState('');
  const [over, setOver] = useState(false);
  const drop = (event: DragEvent) => {
    event.preventDefault();
    setOver(false);
    const file = event.dataTransfer.files[0];
    if (file) upload.mutate(file);
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-3">
        <p>
          {overview.export_date ? (
            <>
              Your newest export is from <strong>{day(overview.export_date)}</strong>, with {overview.people.toLocaleString('en-GB')} people.
            </>
          ) : (
            'Nothing is imported yet. Add your LinkedIn export below.'
          )}
        </p>
        <Button variant="outline" size="sm" disabled={busy} onClick={() => again.mutate()}>
          {busy && <Spinner data-icon="inline-start" />}
          Read the files again
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <label
          className={cn('flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed p-8 text-center focus-within:ring-2 focus-within:ring-ring', over && 'bg-accent')}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }}
          onDragLeave={() => setOver(false)}
          onDrop={drop}
        >
          <Upload className="size-6 text-primary" />
          <span className="font-semibold">Drop your LinkedIn export here, or choose it</span>
          <span className="text-muted-foreground">The .zip LinkedIn emails you, or a .txt copy of your connections page.</span>
          <input type="file" accept=".zip,.txt" className="sr-only" onChange={(e) => { const f = e.target.files?.[0]; if (f) upload.mutate(f); e.target.value = ''; }} />
        </label>
        <Field>
          <FieldLabel htmlFor="paste">Or paste your connections page</FieldLabel>
          <Textarea id="paste" rows={5} value={text} onChange={(e) => setText(e.target.value)} />
          <FieldDescription>Copy the list that shows names, headlines and "Connected on". This fills missing titles.</FieldDescription>
          <Button className="w-fit" disabled={text.length < 20 || busy} onClick={() => paste.mutate(text, { onSuccess: () => setText('') })}>
            Import the text
          </Button>
        </Field>
      </div>

      <section hidden={!overview.imports.length}>
        <h2 className="pb-2 font-semibold">What changed</h2>
        <ul className="divide-y rounded-lg border">
          {overview.imports.map((past) => (
            <li key={past.at} className="flex flex-col gap-1 p-3">
              <p>
                <strong>{dayTime(past.at)}</strong>: {past.new_people} new people, {past.job_changes.length} job changes, {past.new_replies.length} new replies.
              </p>
              <Changes title="Answered" items={past.new_replies} />
              <Changes title="Changed job" items={past.job_changes} detail />
              <Changes title="New" items={past.new_names} />
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function Changes({ title, items, detail }: { title: string; items: Schema['Difference'][]; detail?: boolean }) {
  if (!items.length) return null;
  return (
    <details>
      <summary className="cursor-pointer text-muted-foreground">
        {title} ({items.length})
      </summary>
      <ul className="flex flex-col gap-1 pl-4 pt-1">
        {items.map((item) => (
          <li key={item.key} className="flex flex-wrap gap-x-2">
            <PersonLink id={item.key} name={item.name} />
            {detail && <span className="text-muted-foreground">{item.was} → {item.now}</span>}
          </li>
        ))}
      </ul>
    </details>
  );
}
