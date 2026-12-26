import { useEffect } from 'react';

import type { Schema } from '@/lib/api';

export const canNotify = () => 'Notification' in window;

/** While the app is open: one browser notification a day when something is due. */
export function useDueNotification(today: Schema['Today'] | undefined) {
  useEffect(() => {
    if (!today || !canNotify() || Notification.permission !== 'granted') return;
    const parts = [
      today.replies_waiting && `${today.replies_waiting} replies waiting`,
      today.followups_due && `${today.followups_due} follow-ups due`,
      today.reminders_due && `${today.reminders_due} reminders due`,
    ].filter(Boolean);
    if (!parts.length || localStorage.getItem('notified') === today.date) return;
    localStorage.setItem('notified', today.date);
    new Notification('Outreach: today', { body: parts.join(', '), icon: '/favicon.svg' });
  }, [today]);
}
