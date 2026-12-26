import { PersonMessage } from './person-message';
import type { ViewProps } from './use-queue';

/** One person at a time, with the next ones beside. */
export function FocusView({ queue }: ViewProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_240px]">
      <div className="rounded-lg border p-4 md:p-5">
        <PersonMessage key={queue[0].key} item={queue[0]} keys />
      </div>
      <aside>
        <h2 className="pb-2 font-semibold">Next</h2>
        <ol className="flex flex-col">
          {queue.slice(1, 9).map((item) => (
            <li key={item.key} className="border-b py-2 last:border-0">
              <p className="truncate font-medium">{item.name}</p>
              <p className="truncate text-[13px] text-muted-foreground">{item.company || item.position}</p>
            </li>
          ))}
        </ol>
        {queue.length > 9 && <p className="pt-2 text-[13px] text-muted-foreground">and {queue.length - 9} more</p>}
      </aside>
    </div>
  );
}
