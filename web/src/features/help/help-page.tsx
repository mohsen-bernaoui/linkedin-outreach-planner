import { useQuery } from '@tanstack/react-query';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

import { PageHeader } from '@/components/page-header';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { api, unwrap, type Schema } from '@/lib/api';

export default function HelpPage() {
  const help = useQuery({ queryKey: ['help'], queryFn: () => unwrap(api.GET('/api/help')) });

  return (
    <>
      <PageHeader title="Help" hint="How to talk to each person, what to answer, and your preparation sheets." />
      {help.isError ? (
        <ErrorNote error={help.error} retry={help.refetch} />
      ) : !help.data ? (
        <LoadingRows />
      ) : (
        <Tabs defaultValue="how">
          <TabsList className="h-auto flex-wrap">
            <TabsTrigger value="how">How the app works</TabsTrigger>
            <TabsTrigger value="roles">Who to say what to</TabsTrigger>
            <TabsTrigger value="replies">Ready answers</TabsTrigger>
            {help.data.docs.map((doc) => (
              <TabsTrigger key={doc.name} value={doc.name}>
                {doc.title}
              </TabsTrigger>
            ))}
          </TabsList>
          <TabsContent value="how" className="pt-3">
            <HowTo />
          </TabsContent>
          <TabsContent value="roles" className="pt-3">
            <Roles roles={help.data.roles} />
          </TabsContent>
          <TabsContent value="replies" className="pt-3">
            <ul className="divide-y rounded-lg border">
              {help.data.replies.map((answer) => (
                <li key={answer.when} className="p-3">
                  <h2 className="font-semibold">{answer.when}</h2>
                  <p className="pt-1">{answer.EN}</p>
                  <p className="pt-1 text-muted-foreground" lang="fr">
                    {answer.FR}
                  </p>
                </li>
              ))}
            </ul>
          </TabsContent>
          {help.data.docs.map((doc) => (
            <TabsContent key={doc.name} value={doc.name} className="pt-3">
              <Doc text={doc.text} />
            </TabsContent>
          ))}
        </Tabs>
      )}
    </>
  );
}

function HowTo() {
  const steps: [string, string][] = [
    ['Each morning', 'Open Today. Answer replies, send follow-ups, then the list. Ten per sitting, about two minutes apart.'],
    ['To send', 'Copy the message, open the profile, paste it, attach the resume if you want, send, then press Mark sent.'],
    ['When someone answers', 'Open Replies, pick a ready answer, adjust it, send it, and set what came of it.'],
    ['Once a week', 'Open Progress. See who answers most and write to more of them.'],
    ['Once a month', 'Ask LinkedIn for a new data export and add it under Import and data.'],
    ['If LinkedIn warns you', 'Press "LinkedIn warned me" on Today and stop until tomorrow.'],
    ['Made a mistake', 'Press Undo on the notice, or open the person and use History.'],
  ];
  return (
    <dl className="divide-y rounded-lg border">
      {steps.map(([when, what]) => (
        <div key={when} className="grid gap-1 p-3 sm:grid-cols-[200px_1fr]">
          <dt className="font-semibold">{when}</dt>
          <dd>{what}</dd>
        </div>
      ))}
    </dl>
  );
}

function Roles({ roles }: { roles: Schema['RoleAdvice'][] }) {
  return (
    <div className="overflow-x-auto rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Who</TableHead>
            <TableHead>They care about</TableHead>
            <TableHead>Lead with</TableHead>
            <TableHead>Ask for</TableHead>
            <TableHead>Avoid</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {roles.map((role) => (
            <TableRow key={role.name} className="align-top">
              <TableCell className="font-semibold">{role.name}</TableCell>
              <TableCell>{role.cares}</TableCell>
              <TableCell>{role.lead}</TableCell>
              <TableCell>{role.ask}</TableCell>
              <TableCell>{role.avoid}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

function Doc({ text }: { text: string }) {
  return (
    <article className="flex max-w-[75ch] flex-col gap-3 [&_a]:underline [&_h1]:text-[22px] [&_h1]:font-semibold [&_h2]:pt-3 [&_h2]:text-[18px] [&_h2]:font-semibold [&_h3]:font-semibold [&_li]:ml-5 [&_ol]:list-decimal [&_table]:w-full [&_td]:border [&_td]:p-2 [&_th]:border [&_th]:p-2 [&_th]:text-left [&_ul]:list-disc">
      <Markdown remarkPlugins={[remarkGfm]}>{text}</Markdown>
    </article>
  );
}
