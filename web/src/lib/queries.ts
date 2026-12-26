import { useQuery } from '@tanstack/react-query';

import { api, unwrap } from './api';

/** Today's numbers and list. Refreshed every few minutes so reminders appear while the app is open. */
export const useToday = () =>
  useQuery({ queryKey: ['today'], queryFn: () => unwrap(api.GET('/api/today')), refetchInterval: 5 * 60_000 });
