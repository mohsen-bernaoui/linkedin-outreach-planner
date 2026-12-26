import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from 'recharts';

import { Button } from '@/components/ui/button';
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from '@/components/ui/chart';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import type { Schema } from '@/lib/api';

type Chart = Schema['Chart'];

/** One colour per series by position; ordered series (priority) use one hue, dark to light. */
function colors(chart: Chart) {
  const set = chart.key === 'groups' ? 'ordinal' : 'chart';
  return chart.series.map((_, i) => `var(--${set}-${i + 1})`);
}

function Bars({ chart }: { chart: Chart }) {
  const palette = colors(chart);
  const config: ChartConfig = Object.fromEntries(chart.series.map((name, i) => [`s${i}`, { label: name, color: palette[i] }]));
  const rows = chart.rows.map((row) => ({ label: row.label, ...Object.fromEntries(chart.series.map((name, i) => [`s${i}`, row[name]])) }));
  const sideways = chart.kind === 'hbar' || (chart.kind === 'stacked' && chart.rows.length > 6);
  const stacked = chart.kind === 'stacked';
  const height = sideways ? Math.max(180, rows.length * (stacked || chart.series.length === 1 ? 30 : 46) + 60) : 260;
  const unit = chart.percent ? '%' : '';

  return (
    <ChartContainer config={config} className="aspect-auto w-full" style={{ height }}>
      <BarChart accessibilityLayer data={rows} layout={sideways ? 'vertical' : 'horizontal'} margin={{ left: 4, right: 16 }} barGap={2}>
        <CartesianGrid vertical={sideways} horizontal={!sideways} />
        {sideways ? (
          <>
            <XAxis type="number" tickLine={false} axisLine={false} allowDecimals={false} unit={unit} />
            <YAxis type="category" dataKey="label" width={170} tickLine={false} axisLine={false} interval={0} />
          </>
        ) : (
          <>
            <XAxis dataKey="label" tickLine={false} axisLine={false} minTickGap={8} />
            <YAxis width={40} tickLine={false} axisLine={false} allowDecimals={false} unit={unit} />
          </>
        )}
        <ChartTooltip content={<ChartTooltipContent />} />
        {chart.series.length > 1 && <ChartLegend content={<ChartLegendContent />} />}
        {chart.series.map((name, i) => (
          <Bar
            key={name}
            dataKey={`s${i}`}
            fill={`var(--color-s${i})`}
            stackId={stacked ? 'all' : undefined}
            maxBarSize={24}
            stroke="hsl(var(--background))"
            strokeWidth={stacked ? 1 : 0}
            radius={stacked ? 0 : sideways ? [0, 4, 4, 0] : [4, 4, 0, 0]}
            isAnimationActive={false}
          />
        ))}
      </BarChart>
    </ChartContainer>
  );
}

function Numbers({ chart }: { chart: Chart }) {
  return (
    <div className="max-h-80 overflow-auto rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>{chart.title}</TableHead>
            {chart.series.map((name) => (
              <TableHead key={name} className="text-right">
                {name}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {chart.rows.map((row) => (
            <TableRow key={row.label}>
              <TableCell>{row.label}</TableCell>
              {chart.series.map((name) => (
                <TableCell key={name} className="text-right">
                  {row[name]}
                  {chart.percent && '%'}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

export function ChartSection({ chart }: { chart: Chart }) {
  const [numbers, setNumbers] = useState(false);
  const empty = !chart.rows.some((row) => chart.series.some((name) => row[name]));
  return (
    <section className="flex min-w-0 flex-col gap-2 border-t pt-4" aria-label={chart.title}>
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-semibold">{chart.title}</h2>
        {!empty && (
          <Button variant="ghost" size="sm" aria-pressed={numbers} onClick={() => setNumbers(!numbers)}>
            {numbers ? 'Show chart' : 'Show numbers'}
          </Button>
        )}
      </div>
      {chart.note && <p className="text-[13px] text-muted-foreground">{chart.note}</p>}
      {empty ? (
        <p className="py-8 text-center text-muted-foreground">No data yet.</p>
      ) : numbers ? (
        <Numbers chart={chart} />
      ) : (
        <Bars chart={chart} />
      )}
    </section>
  );
}
