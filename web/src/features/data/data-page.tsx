import { useQuery } from '@tanstack/react-query';

import { PageHeader } from '@/components/page-header';
import { ErrorNote, LoadingRows } from '@/components/states';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { api, unwrap } from '@/lib/api';
import { DownloadsSection } from './downloads-section';
import { ImportSection } from './import-section';
import { TablesSection } from './tables-section';
import { TitlesSection } from './titles-section';

export default function DataPage() {
  const overview = useQuery({ queryKey: ['data'], queryFn: () => unwrap(api.GET('/api/data')) });

  return (
    <>
      <PageHeader title="Import and data" hint="Once a month, add a new LinkedIn export here. Your notes and statuses stay." />
      {overview.isError ? (
        <ErrorNote error={overview.error} retry={overview.refetch} />
      ) : !overview.data ? (
        <LoadingRows />
      ) : (
        <Tabs defaultValue="import">
          <TabsList className="h-auto flex-wrap">
            <TabsTrigger value="import">Import</TabsTrigger>
            <TabsTrigger value="titles">Missing titles ({overview.data.missing_titles})</TabsTrigger>
            <TabsTrigger value="files">Your export files</TabsTrigger>
            <TabsTrigger value="downloads">Downloads and backups</TabsTrigger>
          </TabsList>
          <TabsContent value="import" className="pt-3">
            <ImportSection overview={overview.data} />
          </TabsContent>
          <TabsContent value="titles" className="pt-3">
            <TitlesSection overview={overview.data} />
          </TabsContent>
          <TabsContent value="files" className="pt-3">
            <TablesSection />
          </TabsContent>
          <TabsContent value="downloads" className="pt-3">
            <DownloadsSection overview={overview.data} />
          </TabsContent>
        </Tabs>
      )}
    </>
  );
}
