import { useQuery } from '@tanstack/react-query';
import { RotateCcw } from 'lucide-react';
import { useEffect, useState } from 'react';

import { PageHeader } from '@/components/page-header';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Field, FieldDescription, FieldGroup, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { cn } from '@/lib/utils';

type Template = Schema['Template'];

export default function MessagesPage() {
  const templates = useQuery({ queryKey: ['templates'], queryFn: () => unwrap(api.GET('/api/templates')) });
  const [language, setLanguage] = useState('EN');
  const [kind, setKind] = useState('');
  const list = templates.data?.filter((t) => t.language === language) ?? [];
  const current = list.find((t) => t.kind === kind) ?? list[0];

  return (
    <>
      <PageHeader title="Messages" hint="The text behind every message. Change it here and the lists use your version.">
        <ToggleGroup type="single" variant="outline" size="sm" value={language} onValueChange={(v) => v && setLanguage(v)} aria-label="Language">
          <ToggleGroupItem value="EN">English</ToggleGroupItem>
          <ToggleGroupItem value="FR">Français</ToggleGroupItem>
        </ToggleGroup>
      </PageHeader>
      {templates.isError ? (
        <ErrorNote error={templates.error} retry={templates.refetch} />
      ) : !current ? (
        <LoadingRows />
      ) : (
        <div className="grid gap-5 md:grid-cols-[220px_minmax(0,1fr)]">
          <ul className="flex max-h-48 flex-col overflow-y-auto rounded-lg border md:max-h-[70vh]">
            {list.map((t) => (
              <li key={t.key}>
                <button
                  type="button"
                  className={cn('flex w-full justify-between gap-2 px-3 py-2 text-left hover:bg-muted', t.key === current.key && 'bg-accent text-accent-foreground')}
                  aria-current={t.key === current.key}
                  onClick={() => setKind(t.kind)}
                >
                  {t.kind}
                  {t.edited && <span className="text-[13px] text-muted-foreground">yours</span>}
                </button>
              </li>
            ))}
          </ul>
          <Editor key={current.key} template={current} />
        </div>
      )}
    </>
  );
}

function Editor({ template }: { template: Template }) {
  const [text, setText] = useState(template.message);
  const [search, setSearch] = useState('');
  const [person, setPerson] = useState<string | null>(null);
  const [shown, setShown] = useState(text);
  useEffect(() => setText(template.message), [template.message]);
  useEffect(() => {
    const timer = setTimeout(() => setShown(text), 300);
    return () => clearTimeout(timer);
  }, [text]);

  const preview = useQuery({
    queryKey: ['preview', template.key, shown, person],
    queryFn: () => unwrap(api.POST('/api/templates/preview', { body: { key: template.key, message: shown, person_key: person } })),
    placeholderData: (previous) => previous,
  });
  const people = useQuery({
    queryKey: ['people', 'pick', search],
    queryFn: () => unwrap(api.GET('/api/people', { params: { query: { q: search, size: 5 } } })),
    enabled: search.trim().length > 1,
  });
  const save = useAction((message: string | null) =>
    unwrap(api.PUT('/api/templates', { body: { key: template.key, message } })),
  );

  return (
    <FieldGroup className="max-w-[75ch] gap-4">
      <Field>
        <FieldLabel htmlFor="template">{template.kind} message</FieldLabel>
        <Textarea id="template" rows={6} value={text} onChange={(e) => setText(e.target.value)} />
        <FieldDescription>Words in braces, like {'{name}'} and {'{company}'}, are filled in for each person. Keep them.</FieldDescription>
      </Field>
      <div className="flex flex-wrap gap-2">
        <Button disabled={text === template.message || !text.trim() || save.isPending} onClick={() => save.mutate(text)}>
          Save
        </Button>
        {template.edited && (
          <Button variant="outline" onClick={() => save.mutate(null)}>
            <RotateCcw data-icon="inline-start" />
            Back to the original
          </Button>
        )}
      </div>
      <Field>
        <FieldLabel htmlFor="preview-person">Preview with</FieldLabel>
        <Input id="preview-person" placeholder="Type a name, or leave empty" value={search} onChange={(e) => { setSearch(e.target.value); setPerson(null); }} />
        {search.trim().length > 1 && !person && !!people.data?.items.length && (
          <div className="flex flex-wrap gap-1">
            {people.data.items.map((p) => (
              <Button key={p.key} variant="outline" size="sm" onClick={() => { setPerson(p.key); setSearch(p.name); }}>
                {p.name}
              </Button>
            ))}
          </div>
        )}
      </Field>
      {preview.data && (
        <div className="rounded-lg bg-muted p-4">
          <p className="whitespace-pre-wrap break-words">{preview.data.text}</p>
          <p className={cn('pt-2 text-[13px]', preview.data.words > 75 ? 'font-medium text-warning' : 'text-muted-foreground')}>
            {preview.data.words} words, for {preview.data.person}.{preview.data.words > 75 && ' Shorter gets more answers.'}
          </p>
        </div>
      )}
    </FieldGroup>
  );
}
