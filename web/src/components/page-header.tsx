import type { ReactNode } from 'react';

import { SidebarTrigger } from '@/components/ui/sidebar';

/** Every page: its name, one sentence on what to do, and its main actions. */
export function PageHeader({ title, hint, children }: { title: string; hint: ReactNode; children?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-3 pb-5">
      <div className="flex min-w-0 items-start gap-2">
        <SidebarTrigger className="-ml-2 -mt-1.5 size-10 shrink-0 md:hidden" />
        <div className="min-w-0">
          <h1 className="text-[22px] font-semibold leading-tight">{title}</h1>
          <p className="max-w-[70ch] text-muted-foreground">{hint}</p>
        </div>
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </header>
  );
}
