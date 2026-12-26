import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { cn } from '@/lib/utils';

const ANY = '__any';

export type Option = { value: string; label: string };
export const options = (values: readonly string[]): Option[] => values.map((value) => ({ value, label: value }));

/** A select from a list. `any` adds a first entry that means "no filter" and gives ''. */
export function OptionSelect({
  value,
  onChange,
  items,
  label,
  any,
  id,
  className,
}: {
  value: string;
  onChange: (value: string) => void;
  items: Option[];
  label: string;
  any?: string;
  id?: string;
  className?: string;
}) {
  return (
    <Select value={value || (any ? ANY : undefined)} onValueChange={(next) => onChange(next === ANY ? '' : next)}>
      <SelectTrigger id={id} className={cn('w-44', className)} aria-label={label}>
        <SelectValue placeholder={label} />
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          {any && <SelectItem value={ANY}>{any}</SelectItem>}
          {items.map((item) => (
            <SelectItem key={item.value} value={item.value}>
              {item.label}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  );
}
