import { zodResolver } from '@hookform/resolvers/zod';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';

import { useTheme, type Theme } from '@/app/theme';
import { OptionSelect, options } from '@/components/option-select';
import { PageHeader } from '@/components/page-header';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel, FieldLegend, FieldSet } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { LOOKS, storedLook, type Look } from '@/lib/looks';

const whole = (min: number, max: number) => z.coerce.number().int('A whole number').min(min, `At least ${min}`).max(max, `At most ${max}`);
const SCHEMA = z.object({
  daily_limit: whole(1, 50),
  followup_slots_later: whole(0, 50),
  first_week_end: z.string().min(1, 'Choose a date'),
  followup_1_days: whole(1, 30),
  followup_2_days: whole(1, 30),
  routine_start: z.string().min(1, 'Choose a date'),
  mix: z.array(z.string()).length(10),
});

const FIELDS: { name: keyof z.infer<typeof SCHEMA>; label: string; type: string; hint: string }[] = [
  { name: 'daily_limit', label: 'Messages a day', type: 'number', hint: '30 is a cautious choice. LinkedIn publishes no safe number.' },
  { name: 'followup_slots_later', label: 'Follow-ups a day', type: 'number', hint: 'Room kept for follow-ups after the first week.' },
  { name: 'followup_1_days', label: 'Days to the first follow-up', type: 'number', hint: '' },
  { name: 'followup_2_days', label: 'Days to the last note', type: 'number', hint: '' },
  { name: 'routine_start', label: 'Routine starts on', type: 'date', hint: '' },
  { name: 'first_week_end', label: 'First week ends on', type: 'date', hint: 'Until then, follow-ups may fill the whole day.' },
];

export default function SettingsPage() {
  const settings = useQuery({ queryKey: ['settings'], queryFn: () => unwrap(api.GET('/api/settings')) });
  return (
    <>
      <PageHeader title="Settings" hint="Your pace, and how the app looks." />
      <div className="flex max-w-2xl flex-col gap-10">
        <Looks />
        {settings.isError ? <ErrorNote error={settings.error} retry={settings.refetch} /> : !settings.data ? <LoadingRows /> : <Pace settings={settings.data} />}
      </div>
    </>
  );
}

function Looks() {
  const { theme, setTheme } = useTheme();
  const [look, setLook] = useState<Look>(storedLook);
  return (
    <FieldGroup className="gap-4">
      <Field>
        <FieldLabel>Today page</FieldLabel>
        <ToggleGroup type="single" variant="outline" className="justify-start" value={look} aria-label="Today page"
          onValueChange={(v) => { if (v) { localStorage.setItem('today-look', v); setLook(v as Look); } }}>
          {LOOKS.map((entry) => (
            <ToggleGroupItem key={entry.value} value={entry.value}>
              {entry.label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
        <FieldDescription>{LOOKS.find((entry) => entry.value === look)?.help}</FieldDescription>
      </Field>
      <Field>
        <FieldLabel>Theme</FieldLabel>
        <ToggleGroup type="single" variant="outline" className="justify-start" value={theme} aria-label="Theme" onValueChange={(v) => v && setTheme(v as Theme)}>
          <ToggleGroupItem value="system">System</ToggleGroupItem>
          <ToggleGroupItem value="light">Light</ToggleGroupItem>
          <ToggleGroupItem value="dark">Dark</ToggleGroupItem>
        </ToggleGroup>
      </Field>
    </FieldGroup>
  );
}

function Pace({ settings }: { settings: Schema['Settings'] }) {
  const form = useForm<z.infer<typeof SCHEMA>>({ resolver: zodResolver(SCHEMA), values: settings.values });
  const save = useAction(async (body: Schema['Values']) => {
    await unwrap(api.PUT('/api/settings', { body }));
    return [];
  });
  const mix = form.watch('mix');

  return (
    <form onSubmit={form.handleSubmit((values) => save.mutate(values as Schema['Values']))}>
      <FieldGroup className="gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          {FIELDS.map((field) => {
            const error = form.formState.errors[field.name];
            return (
              <Field key={field.name} data-invalid={!!error}>
                <FieldLabel htmlFor={field.name}>{field.label}</FieldLabel>
                <Input id={field.name} type={field.type} aria-invalid={!!error} {...form.register(field.name)} />
                {error ? <FieldError>{error.message}</FieldError> : field.hint && <FieldDescription>{field.hint}</FieldDescription>}
              </Field>
            );
          })}
        </div>
        <FieldSet>
          <FieldLegend>Who gets your messages, out of every 10</FieldLegend>
          <div className="grid gap-2 sm:grid-cols-2">
            {mix.map((segment, i) => (
              <OptionSelect
                key={i}
                className="w-full"
                label={`Place ${i + 1} of 10`}
                value={segment}
                items={options(settings.segments)}
                onChange={(value) => form.setValue(`mix.${i}`, value, { shouldDirty: true })}
              />
            ))}
          </div>
        </FieldSet>
        <div className="flex gap-2">
          <Button type="submit" disabled={!form.formState.isDirty || save.isPending}>
            Save
          </Button>
          <Button type="button" variant="outline" onClick={() => FIELDS.map((f) => f.name).concat('mix').forEach((name) => form.setValue(name, settings.defaults[name], { shouldDirty: true }))}>
            Use the defaults
          </Button>
        </div>
      </FieldGroup>
    </form>
  );
}
