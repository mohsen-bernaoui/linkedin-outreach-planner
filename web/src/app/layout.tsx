import { Monitor, Moon, Search, Sun } from 'lucide-react';
import { Suspense, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';

import { NAV, PAGES } from '@/app/nav';
import { useDueNotification } from '@/app/notifications';
import { useTheme, type Theme } from '@/app/theme';
import { PersonPanel } from '@/components/person-panel';
import { SearchCommand } from '@/components/search-command';
import { LoadingRows } from '@/components/states';
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  useSidebar,
} from '@/components/ui/sidebar';
import { Spinner } from '@/components/ui/spinner';
import { useToday } from '@/lib/queries';
import { useTasks } from '@/lib/tasks';

const THEMES: Record<Theme, { next: Theme; label: string; icon: typeof Sun }> = {
  system: { next: 'light', label: 'Theme: system', icon: Monitor },
  light: { next: 'dark', label: 'Theme: light', icon: Sun },
  dark: { next: 'system', label: 'Theme: dark', icon: Moon },
};

function Menu({ onSearch }: { onSearch: () => void }) {
  const { pathname } = useLocation();
  const { setOpenMobile } = useSidebar();
  const today = useToday();
  const tasks = useTasks().filter((task) => task.state === 'running');
  const { theme, setTheme } = useTheme();
  const current = THEMES[theme];
  const badges: Record<string, number | undefined> = {
    '/follow-ups': today.data?.followups_due,
    '/replies': today.data?.replies_waiting,
    '/reminders': today.data?.reminders_due,
  };
  useDueNotification(today.data);

  return (
    <Sidebar>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <span className="px-2 text-[18px] font-bold text-primary">Outreach</span>
          </SidebarMenuItem>
          <SidebarMenuItem>
            <SidebarMenuButton variant="outline" onClick={onSearch}>
              <Search />
              <span>Search</span>
              <kbd className="ml-auto text-[13px] text-muted-foreground">Ctrl K</kbd>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        {NAV.map((group) => (
          <SidebarGroup key={group.label} className="py-0">
            <SidebarGroupLabel>{group.label}</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {group.items.map((item) => (
                  <SidebarMenuItem key={item.to}>
                    <SidebarMenuButton asChild isActive={pathname === item.to}>
                      <NavLink to={item.to} onClick={() => setOpenMobile(false)}>
                        <item.icon />
                        <span>{item.label}</span>
                      </NavLink>
                    </SidebarMenuButton>
                    {!!badges[item.to] && <SidebarMenuBadge>{badges[item.to]}</SidebarMenuBadge>}
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        ))}
      </SidebarContent>
      <SidebarFooter>
        {tasks.map((task) => (
          <p key={task.name} className="flex items-center gap-2 px-2 text-[13px] text-muted-foreground">
            <Spinner />
            <span className="truncate">{task.log.at(-1) ?? task.name}</span>
          </p>
        ))}
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton onClick={() => setTheme(current.next)}>
              <current.icon />
              <span>{current.label}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
    </Sidebar>
  );
}

export function Layout() {
  const [search, setSearch] = useState(false);
  return (
    <SidebarProvider>
      <Menu onSearch={() => setSearch(true)} />
      <SidebarInset className="min-w-0">
        <div className="mx-auto w-full max-w-[1200px] p-4 md:p-6">
          <Suspense fallback={<LoadingRows />}>
            <Outlet />
          </Suspense>
        </div>
      </SidebarInset>
      <SearchCommand open={search} onOpenChange={setSearch} pages={PAGES} />
      <PersonPanel />
    </SidebarProvider>
  );
}
