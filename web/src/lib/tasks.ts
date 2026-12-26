import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef } from 'react';
import { toast } from 'sonner';

import { api, unwrap, type Task } from './api';

/** Background jobs: import, title lookups, documents. Refreshes the screen when one finishes. */
export function useTasks() {
  const client = useQueryClient();
  const tasks = useQuery({
    queryKey: ['tasks'],
    queryFn: () => unwrap(api.GET('/api/tasks')),
    refetchInterval: (query) => (query.state.data?.some((t) => t.state === 'running') ? 1500 : false),
  });
  const running = useRef(new Set<string>());

  useEffect(() => {
    for (const task of tasks.data ?? []) {
      if (task.state === 'running') running.current.add(task.name);
      else if (running.current.delete(task.name)) {
        if (task.state === 'done') toast.success(`Finished: ${task.name}`);
        else toast.error(`${task.name}: ${task.log.at(-1) ?? 'failed'}`);
        client.invalidateQueries({ predicate: (q) => q.queryKey[0] !== 'tasks' });
      }
    }
  }, [tasks.data, client]);

  return tasks.data ?? [];
}

export function useStartTask<V = void>(start: (input: V) => Promise<Task>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: start,
    onSuccess: () => client.invalidateQueries({ queryKey: ['tasks'] }),
    onError: (error) => toast.error(error.message),
  });
}
