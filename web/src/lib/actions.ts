import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';

import { api, unwrap, type Change } from './api';

/** A change you make: refreshes what is on screen and offers Undo. */
export function useAction<V>(run: (input: V) => Promise<Change | Change[]>) {
  const client = useQueryClient();

  return useMutation({
    mutationFn: run,
    onSuccess(result) {
      const changes = Array.isArray(result) ? result : [result];
      client.invalidateQueries();
      if (!changes.length) return;
      toast.success(changes.length === 1 ? changes[0].label : `Changed ${changes.length} people`, {
        action: {
          label: 'Undo',
          onClick: async () => {
            try {
              for (const change of [...changes].reverse()) {
                await unwrap(
                  api.POST('/api/activities/{activity_id}/undo', { params: { path: { activity_id: change.id } } }),
                );
              }
              toast('Undone');
            } catch (error) {
              toast.error((error as Error).message);
            }
            client.invalidateQueries();
          },
        },
      });
    },
    onError: (error) => toast.error(error.message),
  });
}
