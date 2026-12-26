import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { Building2, ExternalLink, Search } from 'lucide-react';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import { StatusBadge } from '@/components/badges';
import { DataTable, type Column } from '@/components/data-table';
import { PageHeader } from '@/components/page-header';
import { Pager } from '@/components/pager';
import { PersonLink } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Input } from '@/components/ui/input';
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { api, unwrap, type Schema } from '@/lib/api';
import { day, plural } from '@/lib/format';

type Company = Schema['Company'];
const SIZE = 50;

const COLUMNS: Column<Company>[] = [
  { header: 'Company', cell: (c) => <span className="block max-w-40 truncate font-semibold sm:max-w-72">{c.name}</span> },
  { header: 'People', cell: (c) => c.contacts },
  { header: 'Messaged', cell: (c) => c.messaged, className: 'hidden sm:table-cell' },
  { header: 'Answered', cell: (c) => c.replied, className: 'hidden sm:table-cell' },
  { header: 'Jobs', cell: (c) => c.jobs || '' },
  { header: 'Applications', cell: (c) => c.applications || '', className: 'hidden sm:table-cell' },
];

export default function CompaniesPage() {
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const companies = useQuery({
    queryKey: ['companies', q, page],
    queryFn: () => unwrap(api.GET('/api/companies', { params: { query: { q, page, size: SIZE } } })),
    placeholderData: keepPreviousData,
  });
  const show = (key: string | null) =>
    setParams((current) => {
      const next = new URLSearchParams(current);
      if (key) next.set('company', key);
      else next.delete('company');
      return next;
    });

  return (
    <>
      <PageHeader title="Companies" hint="Where you know someone. Companies with open jobs or your applications come first." />
      <div className="relative max-w-sm pb-3">
        <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
        <Input className="pl-8" placeholder="Company name" aria-label="Search companies" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
      </div>
      {companies.isError ? (
        <ErrorNote error={companies.error} retry={companies.refetch} />
      ) : !companies.data ? (
        <LoadingRows rows={10} />
      ) : !companies.data.items.length ? (
        <EmptyState icon={Building2} title="No company matches" />
      ) : (
        <>
          <DataTable columns={COLUMNS} rows={companies.data.items} id={(c) => c.key} onOpen={(c) => show(c.key)} />
          <Pager page={page} size={SIZE} total={companies.data.total} onPage={setPage} />
        </>
      )}
      <CompanyPanel company={params.get('company')} onClose={() => show(null)} />
    </>
  );
}

function CompanyPanel({ company, onClose }: { company: string | null; onClose: () => void }) {
  const detail = useQuery({
    queryKey: ['company', company],
    queryFn: () => unwrap(api.GET('/api/company', { params: { query: { key: company! } } })),
    enabled: !!company,
  });
  const data = detail.data;

  return (
    <Sheet open={!!company} onOpenChange={(open) => !open && onClose()}>
      <SheetContent className="flex w-full flex-col gap-5 overflow-y-auto sm:max-w-xl">
        <SheetHeader className="text-left">
          <SheetTitle className="break-words">{data?.name ?? 'Company'}</SheetTitle>
          <SheetDescription>{data ? plural(data.contacts.length, 'person', 'people') : 'Loading'}</SheetDescription>
        </SheetHeader>
        {detail.isError && <ErrorNote error={detail.error} />}
        {!data && !detail.isError && <LoadingRows />}
        {!!data?.jobs.length && (
          <section>
            <h3 className="pb-1 font-semibold">Jobs</h3>
            <ul className="flex flex-col gap-1">
              {data.jobs.map((job) => (
                <li key={job.url}>
                  <a className="inline-flex items-center gap-1 underline underline-offset-4" href={job.url} target="_blank" rel="noreferrer">
                    {job.title} <ExternalLink className="size-3.5" />
                  </a>
                  <span className="text-muted-foreground"> {job.location}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
        {!!data?.applications.length && (
          <section>
            <h3 className="pb-1 font-semibold">Your applications</h3>
            <ul className="flex flex-col gap-1">
              {data.applications.map((a) => (
                <li key={a.id}>
                  {a.title} <span className="text-muted-foreground">{a.stage} {day(a.date)}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
        {!!data?.contacts.length && (
          <section>
            <h3 className="pb-1 font-semibold">People</h3>
            <ul className="divide-y">
              {data.contacts.map((p) => (
                <li key={p.key} className="flex items-center justify-between gap-3 py-2">
                  <span className="min-w-0">
                    <PersonLink id={p.key} name={p.name} />
                    <span className="block truncate text-[13px] text-muted-foreground">{p.position}</span>
                  </span>
                  <StatusBadge status={p.status} />
                </li>
              ))}
            </ul>
          </section>
        )}
      </SheetContent>
    </Sheet>
  );
}
