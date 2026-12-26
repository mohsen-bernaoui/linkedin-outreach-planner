import { useQuery } from '@tanstack/react-query';
import { Briefcase, ExternalLink, FileText, Search } from 'lucide-react';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import { CoverLetterDialog, type LetterStart } from '@/components/cover-letter-dialog';
import { OptionSelect, options } from '@/components/option-select';
import { PageHeader } from '@/components/page-header';
import { Pager } from '@/components/pager';
import { PersonLink } from '@/components/person-link';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useAction } from '@/lib/actions';
import { api, unwrap, type Schema } from '@/lib/api';
import { plural } from '@/lib/format';

type Job = Schema['Job'];
const SIZE = 20;

export default function JobsPage() {
  const [params] = useSearchParams();
  const [q, setQ] = useState(params.get('q') ?? '');
  const [fit, setFit] = useState('');
  const [known, setKnown] = useState('');
  const [page, setPage] = useState(1);
  const [letter, setLetter] = useState<LetterStart | null>(null);
  const jobs = useQuery({ queryKey: ['jobs'], queryFn: () => unwrap(api.GET('/api/jobs')) });

  const words = q.toLowerCase();
  const found = (jobs.data ?? []).filter(
    (j) =>
      `${j.title} ${j.company} ${j.location}`.toLowerCase().includes(words) &&
      (!fit || j.fit === fit) &&
      (!known || j.contact_count > 0),
  );
  const fits = [...new Set((jobs.data ?? []).map((j) => j.fit).filter(Boolean))];

  return (
    <>
      <PageHeader title="Jobs" hint="Jobs you saved and postings you added. Where you know someone, message them before you apply." />
      <div className="flex flex-wrap items-center gap-2 pb-3">
        <div className="relative min-w-52 flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input className="pl-8" placeholder="Title, company or place" aria-label="Search jobs" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        </div>
        <OptionSelect label="Fit" any="Any fit" value={fit} items={options(fits)} onChange={(v) => { setFit(v); setPage(1); }} />
        <OptionSelect label="People you know" any="All jobs" value={known} items={[{ value: 'yes', label: 'Where I know someone' }]} onChange={(v) => { setKnown(v); setPage(1); }} />
      </div>
      {jobs.isError ? (
        <ErrorNote error={jobs.error} retry={jobs.refetch} />
      ) : !jobs.data ? (
        <LoadingRows />
      ) : !found.length ? (
        <EmptyState icon={Briefcase} title="No job matches">
          Change the filters. Jobs come from your export's saved jobs, or from data/jobs.json.
        </EmptyState>
      ) : (
        <>
          <ul className="divide-y rounded-lg border">
            {found.slice((page - 1) * SIZE, page * SIZE).map((job) => (
              <Row key={job.url} job={job} onLetter={() => setLetter({ company: job.company, role: job.title, city: job.location, track: job.resume as Schema['Letter']['track'] })} />
            ))}
          </ul>
          <Pager page={page} size={SIZE} total={found.length} onPage={setPage} />
        </>
      )}
      <CoverLetterDialog start={letter} onClose={() => setLetter(null)} />
    </>
  );
}

function Row({ job, onLetter }: { job: Job; onLetter: () => void }) {
  const track = useAction((stage: string) => unwrap(api.POST('/api/jobs/track', { body: { url: job.url, stage } })));
  return (
    <li className="flex flex-col gap-2 p-4 md:flex-row md:items-start md:justify-between">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <a className="inline-flex items-center gap-1 break-words font-semibold underline-offset-4 hover:underline" href={job.url} target="_blank" rel="noreferrer">
            {job.title} <ExternalLink className="size-3.5 shrink-0" />
          </a>
          {job.fit && <Badge variant="outline">{job.fit}</Badge>}
          {job.stage && <Badge variant="secondary">{job.stage}</Badge>}
        </div>
        <p className="text-muted-foreground">
          {[job.company, job.location, job.posted].filter(Boolean).join(' · ')}
          {job.resume && ` · send the ${job.resume} resume`}
        </p>
        {job.skills && <p className="break-words text-[13px] text-muted-foreground">Asks for: {job.skills}</p>}
        {job.flags && <p className="text-[13px] text-warning">{job.flags}</p>}
        {job.contact_count > 0 && (
          <p className="flex flex-wrap items-center gap-x-3 pt-1">
            <span className="text-primary">You know {plural(job.contact_count, 'person', 'people')} there:</span>
            {job.contacts.map((p) => (
              <PersonLink key={p.key} id={p.key} name={p.name} />
            ))}
          </p>
        )}
        {job.poster && (
          <p className="text-[13px]">
            Posted by{' '}
            <a className="underline underline-offset-4" href={job.poster_url} target="_blank" rel="noreferrer">
              {job.poster}
            </a>
          </p>
        )}
      </div>
      <div className="flex shrink-0 flex-wrap gap-2">
        <Button variant="outline" size="sm" onClick={onLetter}>
          <FileText data-icon="inline-start" />
          Cover letter
        </Button>
        {!job.stage && (
          <Button variant="outline" size="sm" onClick={() => track.mutate('To apply')}>
            To apply
          </Button>
        )}
        {job.stage !== 'Applied' && job.stage !== 'Interview' && (
          <Button size="sm" onClick={() => track.mutate('Applied')}>
            I applied
          </Button>
        )}
      </div>
    </li>
  );
}
