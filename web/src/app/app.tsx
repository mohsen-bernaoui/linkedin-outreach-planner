import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { lazy } from 'react';
import { createBrowserRouter, RouterProvider } from 'react-router-dom';

import { Layout } from '@/app/layout';
import { Toaster } from '@/components/ui/sonner';
import { TooltipProvider } from '@/components/ui/tooltip';
import { TodayPage } from '@/features/today/today-page';

const client = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false } },
});

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <TodayPage /> },
      { path: '/follow-ups', Component: lazy(() => import('@/features/followups/followups-page')) },
      { path: '/replies', Component: lazy(() => import('@/features/replies/replies-page')) },
      { path: '/reminders', Component: lazy(() => import('@/features/reminders/reminders-page')) },
      { path: '/people', Component: lazy(() => import('@/features/people/people-page')) },
      { path: '/companies', Component: lazy(() => import('@/features/companies/companies-page')) },
      { path: '/messages', Component: lazy(() => import('@/features/messages/messages-page')) },
      { path: '/jobs', Component: lazy(() => import('@/features/jobs/jobs-page')) },
      { path: '/applications', Component: lazy(() => import('@/features/applications/applications-page')) },
      { path: '/documents', Component: lazy(() => import('@/features/documents/documents-page')) },
      { path: '/progress', Component: lazy(() => import('@/features/progress/progress-page')) },
      { path: '/data', Component: lazy(() => import('@/features/data/data-page')) },
      { path: '/settings', Component: lazy(() => import('@/features/settings/settings-page')) },
      { path: '/help', Component: lazy(() => import('@/features/help/help-page')) },
      { path: '*', element: <TodayPage /> },
    ],
  },
], {
  future: {
    v7_relativeSplatPath: true,
    v7_fetcherPersist: true,
    v7_normalizeFormMethod: true,
    v7_partialHydration: true,
    v7_skipActionErrorRevalidation: true,
  },
});

export function App() {
  return (
    <QueryClientProvider client={client}>
      <TooltipProvider>
        <RouterProvider router={router} future={{ v7_startTransition: true }} />
        <Toaster position="bottom-right" />
      </TooltipProvider>
    </QueryClientProvider>
  );
}
