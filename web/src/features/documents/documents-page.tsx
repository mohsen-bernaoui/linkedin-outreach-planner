import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FileDown, FileText, RefreshCw } from 'lucide-react';
import { useEffect, useState } from 'react';
import { toast } from 'sonner';

import { ConfirmButton } from '@/components/confirm-button';
import { CoverLetterDialog, type LetterStart } from '@/components/cover-letter-dialog';
import { PageHeader } from '@/components/page-header';
import { EmptyState, ErrorNote, LoadingRows } from '@/components/states';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Spinner } from '@/components/ui/spinner';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import { api, fileUrl, unwrap, type Schema } from '@/lib/api';
import { day } from '@/lib/format';
import { useStartTask, useTasks } from '@/lib/tasks';

const KINDS = ['Resumes', 'Cover letters', 'Your cover letters', 'Freelance offer'];

export default function DocumentsPage() {
  const files = useQuery({ queryKey: ['documents'], queryFn: () => unwrap(api.GET('/api/documents')) });
  const make = useStartTask(() => unwrap(api.POST('/api/documents/regenerate')));
  const making = useTasks().some((t) => t.name === 'documents' && t.state === 'running');
  const [letter, setLetter] = useState<LetterStart | null>(null);

  return (
    <>
      <PageHeader title="Documents" hint="Resumes, cover letters and your freelance offer. Download, or change the text and make them again.">
        <Button onClick={() => setLetter({})}>
          <FileText data-icon="inline-start" />
          New cover letter
        </Button>
        <Button variant="outline" onClick={() => make.mutate()} disabled={making}>
          {making ? <Spinner data-icon="inline-start" /> : <RefreshCw data-icon="inline-start" />}
          Make all again
        </Button>
      </PageHeader>
      <Tabs defaultValue="files">
        <TabsList>
          <TabsTrigger value="files">Files</TabsTrigger>
          <TabsTrigger value="text">Edit the text</TabsTrigger>
        </TabsList>
        <TabsContent value="files">
          {files.isError ? (
            <ErrorNote error={files.error} retry={files.refetch} />
          ) : !files.data ? (
            <LoadingRows />
          ) : !files.data.length ? (
            <EmptyState icon={FileText} title="No documents yet">
              Press "Make all again".
            </EmptyState>
          ) : (
            <div className="grid gap-6 lg:grid-cols-2">
              {KINDS.map((kind) => (
                <Group key={kind} kind={kind} files={files.data.filter((f) => f.kind === kind)} />
              ))}
            </div>
          )}
        </TabsContent>
        <TabsContent value="text">
          <Editor />
        </TabsContent>
      </Tabs>
      <CoverLetterDialog start={letter} onClose={() => setLetter(null)} />
    </>
  );
}

function Group({ kind, files }: { kind: string; files: Schema['File'][] }) {
  if (!files.length) return null;
  const stems = [...new Set(files.map((f) => f.name.replace(/\.(pdf|docx)$/, '')))];
  return (
    <section>
      <h2 className="pb-1 font-semibold">{kind}</h2>
      <ul className="divide-y rounded-lg border">
        {stems.map((stem) => {
          const mine = files.filter((f) => f.name.startsWith(`${stem}.`));
          return (
            <li key={stem} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
              <span className="min-w-0">
                <span className="block break-all">{stem.split('/').at(-1)?.replace(/^Resume_/, '').replace(/_/g, ' ')}</span>
                <span className="text-[13px] text-muted-foreground">made {day(mine[0].updated)}</span>
              </span>
              <span className="flex gap-1">
                {mine.map((f) => (
                  <Button key={f.name} variant="outline" size="sm" asChild>
                    <a href={fileUrl(f.name)} download>
                      <FileDown data-icon="inline-start" />
                      {f.name.endsWith('.pdf') ? 'PDF' : 'Word'}
                    </a>
                  </Button>
                ))}
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function Editor() {
  const client = useQueryClient();
  const content = useQuery({ queryKey: ['content'], queryFn: () => unwrap(api.GET('/api/documents/content')) });
  const [text, setText] = useState('');
  useEffect(() => {
    if (content.data) setText(content.data.text);
  }, [content.data]);
  const done = (message: string) => () => {
    toast.success(message);
    client.invalidateQueries({ queryKey: ['content'] });
  };
  const save = useMutation({
    mutationFn: () => unwrap(api.PUT('/api/documents/content', { body: { text } })),
    onSuccess: done('Saved. Press "Make all again" to update the files.'),
  });
  const reset = useMutation({
    mutationFn: () => unwrap(api.DELETE('/api/documents/content')),
    onSuccess: done('Back to the original text.'),
    onError: (error) => toast.error(error.message),
  });

  if (content.isError) return <ErrorNote error={content.error} />;
  if (!content.data) return <LoadingRows />;
  return (
    <div className="flex flex-col gap-3">
      <p className="text-muted-foreground">
        The words of every document. Change the text between the quotes; keep the names on the left. Saving first checks that each document can still be made.
      </p>
      {save.isError && (
        <Alert variant="destructive">
          <AlertDescription className="whitespace-pre-wrap">{save.error.message}</AlertDescription>
        </Alert>
      )}
      <Textarea aria-label="Document text" spellCheck={false} rows={22} className="font-mono text-[13px]" value={text} onChange={(e) => setText(e.target.value)} />
      <div className="flex flex-wrap items-center gap-2">
        <Button onClick={() => save.mutate()} disabled={save.isPending || text === content.data.text}>
          {save.isPending && <Spinner data-icon="inline-start" />}
          Save
        </Button>
        {content.data.edited && (
          <ConfirmButton title="Drop your changes to the text?" description="The documents go back to the original text." confirm="Drop my changes" onConfirm={() => reset.mutate()}>
            Back to the original
          </ConfirmButton>
        )}
      </div>
    </div>
  );
}
