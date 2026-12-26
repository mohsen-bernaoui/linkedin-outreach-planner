import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { ConfirmButton } from '@/components/confirm-button';
import { OptionSelect } from '@/components/option-select';
import { Pager } from '@/components/pager';
import { PersonLink } from '@/components/person-link';
import { LoadingRows } from '@/components/states';
import { Input } from '@/components/ui/input';
import { api, unwrap, type Schema } from '@/lib/api';
import { plural } from '@/lib/format';
import { useStartTask } from '@/lib/tasks';

const SIZE = 30;
type Provider = Schema['Lookup']['provider'];

export function TitlesSection({ overview }: { overview: Schema['Overview'] }) {
  const [page, setPage] = useState(1);
  const [provider, setProvider] = useState('');
  const [limit, setLimit] = useState(10);
  const missing = useQuery({
    queryKey: ['missing', page],
    queryFn: () => unwrap(api.GET('/api/data/missing-titles', { params: { query: { page, size: SIZE } } })),
    placeholderData: keepPreviousData,
  });
  const find = useStartTask((body: Schema['Lookup']) => unwrap(api.POST('/api/data/find-titles', { body })));
  const chosen = overview.providers.find((p) => p.name === provider);

  return (
    <div className="flex flex-col gap-4">
      <p className="text-muted-foreground">
        LinkedIn leaves titles out of the export. Paste your connections page under Import (free and exact), or ask a service below. Test 10 names before doing more.
      </p>
      <div className="flex flex-wrap items-center gap-2">
        <OptionSelect
          className="w-72"
          label="Choose a service"
          value={provider}
          items={overview.providers.map((p) => ({ value: p.name, label: p.ready ? p.name : `${p.name} (needs ${p.needs})` }))}
          onChange={setProvider}
        />
        <Input type="number" min={1} max={50} className="w-24" aria-label="How many people" value={limit} onChange={(e) => setLimit(Number(e.target.value))} />
        <ConfirmButton
          disabled={!chosen?.ready}
          title={`Send ${plural(limit, 'name')} to ${provider}?`}
          description="Their names or profile links leave your computer and go to that service. Your messages and notes do not."
          confirm="Send them"
          onConfirm={() => find.mutate({ provider: provider as Provider, limit })}
        >
          Find titles
        </ConfirmButton>
      </div>
      {chosen && !chosen.ready && (
        <p className="text-warning">
          Put {chosen.needs}=your key in the .env file, then run docker compose up -d.
        </p>
      )}
      {!missing.data ? (
        <LoadingRows />
      ) : (
        <>
          <ul className="divide-y rounded-lg border">
            {missing.data.items.map((p) => (
              <li key={p.key} className="flex justify-between gap-3 px-3 py-2">
                <PersonLink id={p.key} name={p.name} />
                <a className="underline underline-offset-4" href={p.url} target="_blank" rel="noreferrer">
                  Profile
                </a>
              </li>
            ))}
          </ul>
          <Pager page={page} size={SIZE} total={missing.data.total} onPage={setPage} />
        </>
      )}
    </div>
  );
}
