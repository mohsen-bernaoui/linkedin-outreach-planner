import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

const STATUS: Record<string, string> = {
  Replied: 'border-primary/40 bg-accent text-accent-foreground',
  Meeting: 'border-success/40 bg-success/10 text-success',
  Applied: 'border-success/40 bg-success/10 text-success',
  Closed: 'text-muted-foreground',
  Skip: 'text-muted-foreground line-through',
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <Badge variant="outline" className={cn('whitespace-nowrap font-medium', STATUS[status])}>
      {status === 'Skip' ? "Don't contact" : status}
    </Badge>
  );
}

export function PriorityBadge({ priority }: { priority: string }) {
  if (!priority) return null;
  return (
    <Badge
      variant="outline"
      className={cn('justify-center px-1.5', priority === 'A' && 'border-primary/40 bg-accent text-accent-foreground')}
    >
      {priority}
    </Badge>
  );
}
