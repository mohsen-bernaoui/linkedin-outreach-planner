import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { useOpenPerson } from '@/components/person-link';
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from '@/components/ui/command';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog';
import { api, unwrap } from '@/lib/api';

/** Ctrl+K: find a page, a person, a company or a job. */
export function SearchCommand({ open, onOpenChange, pages }: { open: boolean; onOpenChange: (open: boolean) => void; pages: { to: string; label: string }[] }) {
  const [text, setText] = useState('');
  const navigate = useNavigate();
  const openPerson = useOpenPerson();
  const found = useQuery({
    queryKey: ['search', text],
    queryFn: () => unwrap(api.GET('/api/search', { params: { query: { q: text } } })),
    enabled: open && text.trim().length > 1,
    placeholderData: (previous) => previous,
  });

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        onOpenChange(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onOpenChange]);

  const go = (action: () => void) => () => {
    onOpenChange(false);
    setText('');
    action();
  };
  const data = text.trim().length > 1 ? found.data : undefined;
  const shownPages = pages.filter((p) => p.label.toLowerCase().includes(text.trim().toLowerCase()));

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="overflow-hidden p-0">
        <DialogTitle className="sr-only">Search</DialogTitle>
        <DialogDescription className="sr-only">Find a page, a person, a company or a job.</DialogDescription>
        <Command shouldFilter={false}>
          <CommandInput placeholder="Search people, companies, jobs, pages" value={text} onValueChange={setText} />
          <CommandList className="max-h-[60vh]">
            <CommandEmpty>Nothing found.</CommandEmpty>
            {!!data?.people.length && (
              <CommandGroup heading="People">
                {data.people.map((p) => (
                  <CommandItem key={p.key} value={p.key} onSelect={go(() => openPerson(p.key))}>
                    <span className="truncate">{p.name}</span>
                    <span className="ml-auto truncate text-muted-foreground">{p.company}</span>
                  </CommandItem>
                ))}
              </CommandGroup>
            )}
            {!!data?.companies.length && (
              <CommandGroup heading="Companies">
                {data.companies.map((c) => (
                  <CommandItem key={c.key} value={`company ${c.key}`} onSelect={go(() => navigate(`/companies?company=${encodeURIComponent(c.key)}`))}>
                    <span className="truncate">{c.name}</span>
                    <span className="ml-auto text-muted-foreground">{c.contacts} contacts</span>
                  </CommandItem>
                ))}
              </CommandGroup>
            )}
            {!!data?.jobs.length && (
              <CommandGroup heading="Jobs">
                {data.jobs.map((j) => (
                  <CommandItem key={j.url} value={`job ${j.url}`} onSelect={go(() => navigate(`/jobs?q=${encodeURIComponent(j.title)}`))}>
                    <span className="truncate">{j.title}</span>
                    <span className="ml-auto truncate text-muted-foreground">{j.company}</span>
                  </CommandItem>
                ))}
              </CommandGroup>
            )}
            {!!shownPages.length && (
              <CommandGroup heading="Pages">
                {shownPages.map((p) => (
                  <CommandItem key={p.to} value={`page ${p.to}`} onSelect={go(() => navigate(p.to))}>
                    {p.label}
                  </CommandItem>
                ))}
              </CommandGroup>
            )}
          </CommandList>
        </Command>
      </DialogContent>
    </Dialog>
  );
}
