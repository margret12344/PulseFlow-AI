import { Building2, MapPin, Tags } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { useCategories, useDepartments, useLocations } from '@/api/queries';
import type { Ref } from '@/api/types';
import { Empty, ErrorNotice, Loading, PageHeading, Refresh, Section } from '@/components/common';
import { lookup } from '@/lib/utils';

function ReferenceList({ title, description, icon: Icon, query, entry }: {
  title: string; description: string; icon: LucideIcon;
  query: { data?: (Ref & { detail: string | null })[]; isPending: boolean; isError: boolean; isFetching: boolean; error: unknown; refetch: () => unknown };
  entry: string;
}) {
  return <Section title={title} description={description} action={<Refresh busy={query.isFetching} onClick={() => void query.refetch()} />}>
    {query.isPending ? <Loading label={`Loading ${title.toLowerCase()}…`} /> : query.isError ? <div className="section-body"><ErrorNotice error={query.error} retry={() => void query.refetch()} /></div>
      : query.data?.length ? <ul className="history-list section-body">{query.data.map((item) => <li key={item.id}>
        <span className="history-icon"><Icon size={17} /></span><div><p className="text-sm font-semibold" dir="auto">{item.name}</p>{item.detail && <p className="subtle wrap-text" dir="auto">{item.detail}</p>}</div>
      </li>)}</ul> : <Empty title={`No ${entry} available`} />}
  </Section>;
}

export function Directory() {
  const departments = useDepartments();
  const categories = useCategories();
  const locations = useLocations();
  return <>
    <PageHeading section="Administration" title="Reference data" description="Browse the hospital IT directory used to route and categorize tickets." />
    <p className="inline-info mb-4">This directory is read-only. Assign departments from an eligible ticket’s detail page.</p>
    <div className="stack">
      <ReferenceList title="Departments" description="Operational teams available for assignment." icon={Building2} entry="departments" query={{ ...departments, data: departments.data?.map((item) => ({ ...item, detail: item.description })) }} />
      <ReferenceList title="Categories" description="Ticket classifications and their default departments." icon={Tags} entry="categories" query={{ ...categories, data: categories.data?.map((item) => ({ ...item, detail: `Default department: ${lookup(departments.data, item.default_department_id, 'None')}` })) }} />
      <ReferenceList title="Locations" description="Hospital locations available on the ticket form." icon={MapPin} entry="locations" query={{ ...locations, data: locations.data?.map((item) => ({ ...item, detail: item.description })) }} />
    </div>
  </>;
}
