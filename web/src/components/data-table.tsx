import type { ReactNode } from 'react';

import { Checkbox } from '@/components/ui/checkbox';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { cn } from '@/lib/utils';

export type Column<T> = {
  header: string;
  cell: (row: T) => ReactNode;
  className?: string;
};

export function DataTable<T>({
  columns,
  rows,
  id,
  onOpen,
  selected,
  onSelect,
}: {
  columns: Column<T>[];
  rows: T[];
  id: (row: T) => string;
  onOpen?: (row: T) => void;
  selected?: Set<string>;
  onSelect?: (next: Set<string>) => void;
}) {
  const all = rows.length > 0 && rows.every((row) => selected?.has(id(row)));
  const toggle = (keys: string[], on: boolean) => {
    const next = new Set(selected);
    keys.forEach((key) => (on ? next.add(key) : next.delete(key)));
    onSelect?.(next);
  };

  return (
    <div className="overflow-x-auto rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            {onSelect && (
              <TableHead className="w-10">
                <Checkbox
                  checked={all}
                  onCheckedChange={(on) => toggle(rows.map(id), on === true)}
                  aria-label="Select all on this page"
                />
              </TableHead>
            )}
            {columns.map((column) => (
              <TableHead key={column.header} className={column.className}>
                {column.header}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow
              key={id(row)}
              className={cn(onOpen && 'cursor-pointer')}
              data-state={selected?.has(id(row)) ? 'selected' : undefined}
              onClick={onOpen ? () => onOpen(row) : undefined}
            >
              {onSelect && (
                <TableCell onClick={(event) => event.stopPropagation()}>
                  <Checkbox
                    checked={selected?.has(id(row)) ?? false}
                    onCheckedChange={(on) => toggle([id(row)], on === true)}
                    aria-label="Select this row"
                  />
                </TableCell>
              )}
              {columns.map((column) => (
                <TableCell key={column.header} className={column.className}>
                  {column.cell(row)}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
