import { useMutation, useQueryClient } from '@tanstack/react-query';
import { FileDown } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { toast } from 'sonner';

import { OptionSelect, options } from '@/components/option-select';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Field, FieldGroup, FieldLabel } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { Spinner } from '@/components/ui/spinner';
import { Textarea } from '@/components/ui/textarea';
import { api, fileUrl, unwrap, type Schema } from '@/lib/api';

export type LetterStart = Partial<Schema['Letter']>;
const EMPTY: Schema['Letter'] = { company: '', city: '', role: '', reason: '', track: 'FullStack', language: 'EN' };

export function CoverLetterDialog({ start, onClose }: { start: LetterStart | null; onClose: () => void }) {
  const [form, setForm] = useState(EMPTY);
  const client = useQueryClient();
  const make = useMutation({
    mutationFn: (body: Schema['Letter']) => unwrap(api.POST('/api/documents/letter', { body })),
    onSuccess: () => client.invalidateQueries({ queryKey: ['documents'] }),
    onError: (error) => toast.error(error.message),
  });

  useEffect(() => {
    if (start) {
      setForm({ ...EMPTY, ...start });
      make.reset();
    }
  }, [start]); // eslint-disable-line

  const set = (part: Partial<Schema['Letter']>) => setForm((current) => ({ ...current, ...part }));
  const submit = (event: FormEvent) => {
    event.preventDefault();
    make.mutate(form);
  };
  const text = (name: 'company' | 'city' | 'role', label: string, required = false) => (
    <Field>
      <FieldLabel htmlFor={`letter-${name}`}>{label}</FieldLabel>
      <Input id={`letter-${name}`} required={required} value={form[name]} onChange={(e) => set({ [name]: e.target.value })} />
    </Field>
  );

  return (
    <Dialog open={!!start} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Cover letter</DialogTitle>
          <DialogDescription>Fill what you know. An empty field stays as a [placeholder] in the file.</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit}>
          <FieldGroup className="gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              {text('company', 'Company', true)}
              {text('city', 'City, country')}
            </div>
            {text('role', 'Role')}
            <Field>
              <FieldLabel htmlFor="letter-reason">Why this company (one sentence)</FieldLabel>
              <Textarea id="letter-reason" rows={2} value={form.reason} onChange={(e) => set({ reason: e.target.value })} />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field>
                <FieldLabel htmlFor="letter-track">Resume</FieldLabel>
                <OptionSelect id="letter-track" className="w-full" label="Resume" value={form.track} items={options(['FullStack', 'AI', 'Java'])} onChange={(v) => set({ track: v as Schema['Letter']['track'] })} />
              </Field>
              <Field>
                <FieldLabel htmlFor="letter-language">Language</FieldLabel>
                <OptionSelect id="letter-language" className="w-full" label="Language" value={form.language} items={options(['EN', 'FR'])} onChange={(v) => set({ language: v as 'EN' | 'FR' })} />
              </Field>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={make.isPending}>
                {make.isPending && <Spinner data-icon="inline-start" />}
                Make the letter
              </Button>
              {make.data &&
                [make.data.pdf, make.data.docx].map((name) => (
                  <a key={name} className="inline-flex items-center gap-1 underline underline-offset-4" href={fileUrl(name)}>
                    <FileDown className="size-4" />
                    {name.endsWith('.pdf') ? 'Download PDF' : 'Download Word'}
                  </a>
                ))}
            </div>
          </FieldGroup>
        </form>
      </DialogContent>
    </Dialog>
  );
}
