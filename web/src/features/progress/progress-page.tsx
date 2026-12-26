import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { PageHeader } from '@/components/page-header';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import { api, unwrap, type Schema } from '@/lib/api';
import { ChartSection } from './chart-card';

export default function ProgressPage() {
  const [months, setMonths] = useState('12');
  const progress = useQuery({
    queryKey: ['progress', months],
    queryFn: () => unwrap(api.GET('/api/progress', { params: { query: { months: Number(months) } } })),
    placeholderData: keepPreviousData,
  });

  return (
    <>
      <PageHeader title="Progress" hint="Look once a week: what you sent, what came back, and what to change.">
        <ToggleGroup type="single" variant="outline" size="sm" value={months} onValueChange={(v) => v && setMonths(v)} aria-label="Period for monthly charts">
          {['6', '12', '24'].map((value) => (
            <ToggleGroupItem key={value} value={value}>
              {value} months
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </PageHeader>
      {progress.isError ? (
        <ErrorNote error={progress.error} retry={progress.refetch} />
      ) : !progress.data ? (
        <LoadingRows rows={8} />
      ) : (
        <>
          <Week rows={progress.data.week} />
          <div className="grid gap-x-8 gap-y-6 xl:grid-cols-2">
            {progress.data.charts.map((chart) => (
              <ChartSection key={chart.key} chart={chart} />
            ))}
          </div>
        </>
      )}
    </>
  );
}

function Week({ rows }: { rows: Schema['Week'][] }) {
  return (
    <div className="mb-6 max-w-xl rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Weekly review</TableHead>
            <TableHead className="text-right">This week</TableHead>
            <TableHead className="text-right">Last week</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={row.label}>
              <TableCell>{row.label}</TableCell>
              <TableCell className="text-right font-semibold">{row.now}</TableCell>
              <TableCell className="text-right text-muted-foreground">{row.before}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
