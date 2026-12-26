import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { Search, Users } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import { PriorityBadge, StatusBadge } from '@/components/badges';
import { DataTable, type Column } from '@/components/data-table';
import { OptionSelect, options } from '@/components/option-select';
import { PageHeader } from '@/components/page-header';
import { Pager } from '@/components/pager';
import { useOpenPerson } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Person, type Schema } from '@/lib/api';
import { count, day, plural } from '@/lib/format';

const SIZE = 50;

const COLUMNS: Column<Person>[] = [
  {
    header: 'Name',
    cell: (p) => <span className="block max-w-40 truncate font-semibold sm:max-w-56">{p.name}</span>,
  },
  { header: 'Position', cell: (p) => <span className="block max-w-56 truncate">{p.position}</span>, className: 'hidden md:table-cell' },
  { header: 'Company', cell: (p) => <span className="block max-w-40 truncate">{p.company}</span>, className: 'hidden sm:table-cell' },
  { header: 'Group', cell: (p) => <span className="whitespace-nowrap">{p.group}</span>, className: 'hidden 2xl:table-cell' },
  { header: 'Priority', cell: (p) => <PriorityBadge priority={p.priority} />, className: 'hidden sm:table-cell' },
  { header: 'Status', cell: (p) => <StatusBadge status={p.status} /> },
  { header: 'Connected', cell: (p) => <span className="whitespace-nowrap">{day(p.connected)}</span>, className: 'hidden lg:table-cell' },
];

export default function PeoplePage() {
  const [params, setParams] = useSearchParams();
  const get = (name: string) => params.get(name) ?? '';
  const page = Number(get('page') || 1);
  const [selected, setSelected] = useState(new Set<string>());
  const open = useOpenPerson();

  const set = (name: string, value: string) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (value) next.set(name, value);
        else next.delete(name);
        if (name !== 'page') next.delete('page');
        return next;
      },
      { replace: true },
    );

  const [text, setText] = useState(get('q'));
  useEffect(() => {
    const timer = setTimeout(() => text !== get('q') && set('q', text), 300);
    return () => clearTimeout(timer);
  }, [text]); // eslint-disable-line

  const query = {
    q: get('q'), view: get('view'), group: get('group'), priority: get('priority'), status: get('status'), role: get('role'),
    sort: get('sort'), page, size: SIZE,
  };
  const people = useQuery({
    queryKey: ['people', query],
    queryFn: () => unwrap(api.GET('/api/people', { params: { query } })),
    placeholderData: keepPreviousData,
  });
  const facets = useQuery({ queryKey: ['facets'], queryFn: () => unwrap(api.GET('/api/people/facets')) });
  const counted = (items: Schema['Count'][] = []) => items.map((c) => ({ value: c.value, label: `${c.value} (${count(c.count)})` }));

  return (
    <>
      <PageHeader title="People" hint="Everyone you are connected to or have messaged. Click a row to see or change it." />
      <div className="flex flex-wrap items-center gap-2 pb-3">
        <div className="relative min-w-52 flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input className="pl-8" placeholder="Name, company or position" aria-label="Search people" value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        <OptionSelect label="View" any="Everyone" value={get('view')} items={counted(facets.data?.views)} onChange={(v) => set('view', v)} />
        <OptionSelect label="Job group" any="All groups" value={get('group')} items={counted(facets.data?.groups)} onChange={(v) => set('group', v)} />
        <OptionSelect label="Role" any="All roles" value={get('role')} items={counted(facets.data?.roles)} onChange={(v) => set('role', v)} />
        <OptionSelect className="w-32" label="Priority" any="Any priority" value={get('priority')} items={options(['A', 'B', 'C'])} onChange={(v) => set('priority', v)} />
        <OptionSelect className="w-36" label="Status" any="Any status" value={get('status')} items={options(facets.data?.statuses ?? [])} onChange={(v) => set('status', v)} />
        <OptionSelect
          className="w-40"
          label="Sort"
          any="By group"
          value={get('sort')}
          items={[
            { value: 'name', label: 'By name' },
            { value: 'connected', label: 'Newest connection' },
            { value: 'last', label: 'Last message' },
          ]}
          onChange={(v) => set('sort', v)}
        />
      </div>
      {selected.size > 0 && <Bulk selected={selected} statuses={facets.data?.statuses ?? []} clear={() => setSelected(new Set())} />}
      {people.isError ? (
        <ErrorNote error={people.error} retry={people.refetch} />
      ) : !people.data ? (
        <LoadingRows rows={10} />
      ) : !people.data.items.length ? (
        <EmptyState
          icon={Users}
          title="No one matches"
          action={
            <Button variant="outline" onClick={() => { setText(''); setParams({}); }}>
              Clear the filters
            </Button>
          }
        />
      ) : (
        <>
          <DataTable columns={COLUMNS} rows={people.data.items} id={(p) => p.key} onOpen={(p) => open(p.key)} selected={selected} onSelect={setSelected} />
          <Pager page={page} size={SIZE} total={people.data.total} onPage={(n) => set('page', String(n))} />
        </>
      )}
    </>
  );
}

function Bulk({ selected, statuses, clear }: { selected: Set<string>; statuses: string[]; clear: () => void }) {
  const bulk = useAction(async (changes: Schema['PersonPatch']) => {
    const done = await unwrap(api.POST('/api/people/bulk', { body: { keys: [...selected], changes } }));
    clear();
    return done;
  });
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2 rounded-lg border bg-accent px-3 py-2 text-accent-foreground">
      <p className="font-semibold">{plural(selected.size, 'person', 'people')} selected</p>
      <OptionSelect className="w-40 bg-background" label="Set priority" value="" items={options(['A', 'B', 'C'])} onChange={(v) => bulk.mutate({ group_priority: v as 'A' })} />
      <OptionSelect className="w-40 bg-background" label="Set status" value="" items={options(statuses)} onChange={(v) => bulk.mutate({ status: v as Schema['PersonPatch']['status'] })} />
      <Button variant="ghost" size="sm" className="ml-auto" onClick={clear}>
        Clear selection
      </Button>
    </div>
  );
}
