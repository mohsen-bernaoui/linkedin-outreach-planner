import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { OptionSelect } from '@/components/option-select';
import { Pager } from '@/components/pager';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { api, unwrap } from '@/lib/api';
import { count, day } from '@/lib/format';

const SIZE = 50;

export function TablesSection() {
  const tables = useQuery({ queryKey: ['tables'], queryFn: () => unwrap(api.GET('/api/data/tables')) });
  const [picked, setPicked] = useState('');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const name = picked || tables.data?.[0]?.name || '';
  const rows = useQuery({
    queryKey: ['table', name, q, page],
    queryFn: () => unwrap(api.GET('/api/data/table', { params: { query: { name, q, page, size: SIZE } } })),
    enabled: !!name,
    placeholderData: keepPreviousData,
  });
  const current = tables.data?.find((t) => t.name === name);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <OptionSelect
          className="w-72"
          label="File"
          value={name}
          items={(tables.data ?? []).map((t) => ({ value: t.name, label: `${t.name} (${count(t.rows)})` }))}
          onChange={(v) => { setPicked(v); setPage(1); setQ(''); }}
        />
        <Input className="w-64" placeholder="Search in this file" aria-label="Search in this file" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        {current && <span className="text-muted-foreground">From the export of {day(current.date)}</span>}
      </div>
      {rows.isError ? (
        <ErrorNote error={rows.error} />
      ) : !rows.data ? (
        <LoadingRows />
      ) : (
        <>
          <div className="max-h-[60vh] overflow-auto rounded-lg border">
            <Table>
              <TableHeader>
                <TableRow>
                  {rows.data.header.map((head, i) => (
                    <TableHead key={i} className="whitespace-nowrap">
                      {head}
                    </TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.data.rows.map((row, i) => (
                  <TableRow key={i}>
                    {row.map((cell, j) => (
                      <TableCell key={j}>
                        <span className="block max-w-72 truncate" title={cell}>
                          {cell}
                        </span>
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <Pager page={page} size={SIZE} total={rows.data.total} onPage={setPage} />
        </>
      )}
    </div>
  );
}
