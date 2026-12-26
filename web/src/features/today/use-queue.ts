import { useQueryClient } from '@tanstack/react-query';

import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';

/** The two ways to leave someone out of today's list. */
export function useLeave() {
  const client = useQueryClient();
  const skip = useAction((key: string) => unwrap(api.POST('/api/person/skip', { params: { query: { key } } })));
  const block = useAction((key: string) => unwrap(api.POST('/api/person/dont-contact', { params: { query: { key } } })));

  return {
    skip: (key: string) => !skip.isPending && skip.mutate(key),
    block: (key: string) => block.mutate(key),
    refresh: () => client.invalidateQueries({ queryKey: ['today'] }),
  };
}

export type ViewProps = { queue: Schema['Message'][] };
