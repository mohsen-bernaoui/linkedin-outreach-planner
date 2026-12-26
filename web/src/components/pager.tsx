import { ChevronLeft, ChevronRight } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { count } from '@/lib/format';

export function Pager({
  page,
  size,
  total,
  onPage,
}: {
  page: number;
  size: number;
  total: number;
  onPage: (page: number) => void;
}) {
  const last = Math.max(1, Math.ceil(total / size));
  return (
    <nav className="flex items-center justify-end gap-3 py-3 text-muted-foreground" aria-label="Pages">
      <span>
        {total ? `${count((page - 1) * size + 1)} to ${count(Math.min(page * size, total))} of ${count(total)}` : 'None'}
      </span>
      <Button variant="outline" size="icon" disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Previous page">
        <ChevronLeft />
      </Button>
      <Button variant="outline" size="icon" disabled={page >= last} onClick={() => onPage(page + 1)} aria-label="Next page">
        <ChevronRight />
      </Button>
    </nav>
  );
}
