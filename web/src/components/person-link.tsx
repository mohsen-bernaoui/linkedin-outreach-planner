import { useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';

import { cn } from '@/lib/utils';

/** The side panel is opened from anywhere through the address bar: ?person=<key>. */
export function useOpenPerson() {
  const [, setParams] = useSearchParams();
  return useCallback(
    (key: string | null) =>
      setParams((current) => {
        const next = new URLSearchParams(current);
        if (key) next.set('person', key);
        else next.delete('person');
        return next;
      }),
    [setParams],
  );
}

export function PersonLink({ id, name, className }: { id: string; name: string; className?: string }) {
  const open = useOpenPerson();
  return (
    <button
      type="button"
      className={cn('truncate text-left font-semibold underline-offset-4 hover:underline', className)}
      onClick={(event) => {
        event.stopPropagation();
        open(id);
      }}
    >
      {name}
    </button>
  );
}
