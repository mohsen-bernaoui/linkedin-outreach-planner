import { useMutation, useQueryClient } from '@tanstack/react-query';
import { FileDown } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Spinner } from '@/components/ui/spinner';
import { api, unwrap, type Schema } from '@/lib/api';
import { dayTime } from '@/lib/format';
import { useStartTask, useTasks } from '@/lib/tasks';

export function DownloadsSection({ overview }: { overview: Schema['Overview'] }) {
  const client = useQueryClient();
  const make = useStartTask(() => unwrap(api.POST('/api/data/export')));
  const busy = useTasks().some((t) => t.name === 'excel and csv' && t.state === 'running');
  const backup = useMutation({
    mutationFn: () => unwrap(api.POST('/api/data/backup')),
    onSuccess: (name) => {
      toast.success(`Saved ${name}`);
      client.invalidateQueries({ queryKey: ['data'] });
    },
    onError: (error) => toast.error(error.message),
  });

  return (
    <div className="flex flex-col gap-6">
      <section className="flex flex-col items-start gap-2">
        <h2 className="font-semibold">Excel and CSV</h2>
        <p className="text-muted-foreground">
          Copies of what is in the app, to keep or to open in Excel. Changes made in these files do not come back.
          {overview.workbook_made && ` Last made ${dayTime(overview.workbook_made)}.`}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button disabled={busy} onClick={() => make.mutate()}>
            {busy && <Spinner data-icon="inline-start" />}
            Make new files
          </Button>
          {overview.workbook_made && (
            <>
              <Button variant="outline" asChild>
                <a href="/api/data/download/workbook">
                  <FileDown data-icon="inline-start" />
                  Excel workbook
                </a>
              </Button>
              <Button variant="outline" asChild>
                <a href="/api/data/download/csv">
                  <FileDown data-icon="inline-start" />
                  CSV files (zip)
                </a>
              </Button>
            </>
          )}
        </div>
        <p className="text-[13px] text-warning">
          The workbook holds your messages, phone, email and identity text. Do not share it.
        </p>
      </section>
      <section className="flex flex-col items-start gap-2">
        <h2 className="font-semibold">Backups of your edits</h2>
        <p className="text-muted-foreground">
          One is made every day and the last 30 are kept in output/backups/db. To bring one back, run
          <code className="mx-1 rounded bg-muted px-1">docker compose run --rm app backup FILE.json</code>
        </p>
        <Button variant="outline" onClick={() => backup.mutate()} disabled={backup.isPending}>
          Back up now
        </Button>
        <p className="text-[13px] text-muted-foreground">{overview.backups.join(', ') || 'No backup yet.'}</p>
      </section>
    </div>
  );
}
