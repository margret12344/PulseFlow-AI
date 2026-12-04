import { useQuery } from '@tanstack/react-query';
import { Plus, Search } from 'lucide-react';
import { Link, useSearchParams } from 'react-router-dom';
import { pageParams, ticketsQuery, useCategories, useDepartments, useLocations } from '@/api/queries';
import { priorities, ticketStatuses, type Ref, type TicketFilters } from '@/api/types';
import { Empty, ErrorNotice, Loading, PageHeading, Pagination, Refresh, Section } from '@/components/common';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/features/auth/session';
import { isUuid } from '@/lib/utils';
import { TicketTable } from './TicketTable';

const size = 20;
const filterKeys = ['search', 'status', 'priority', 'category_id', 'department_id', 'location_id'] as const;

function readFilters(params: URLSearchParams): TicketFilters {
  const filters: TicketFilters = {};
  for (const key of filterKeys) {
    const value = params.get(key)?.trim();
    if (!value || (key.endsWith('_id') && !isUuid(value))) continue;
    filters[key] = value.slice(0, key === 'search' ? 200 : key.endsWith('_id') ? 36 : 30);
  }
  return filters;
}

export function Tickets() {
  const { session } = useAuth();
  const [params, setParams] = useSearchParams();
  const filters = readFilters(params);
  const requestedPage = Number(params.get('page') || 1);
  const page = Number.isInteger(requestedPage) && requestedPage > 0 && requestedPage <= 1_000_000 ? requestedPage - 1 : 0;
  const result = useQuery(ticketsQuery({ ...pageParams(page, size), ...filters }));
  const departments = useDepartments();
  const categories = useCategories();
  const locations = useLocations();
  const rows = result.data?.slice(0, size) ?? [];
  const isFiltered = Object.keys(filters).length > 0;
  const noDepartment = session?.role === 'support' && !session.user.department_id;
  const lookupError = departments.error ?? categories.error ?? locations.error;
  const filterOptions: { key: typeof filterKeys[number]; label: string; options: Ref[]; busy?: boolean }[] = [
    { key: 'status', label: 'Status', options: ticketStatuses.map((name) => ({ id: name, name })) },
    { key: 'priority', label: 'Priority', options: priorities.map((name) => ({ id: name, name })) },
    { key: 'category_id', label: 'Category', options: categories.data ?? [], busy: categories.isPending },
    { key: 'department_id', label: 'Department', options: departments.data ?? [], busy: departments.isPending },
    { key: 'location_id', label: 'Location', options: locations.data ?? [], busy: locations.isPending },
  ];

  function setFilter(key: typeof filterKeys[number], value: string) {
    const next = new URLSearchParams(params);
    if (value.trim()) next.set(key, value.trim());
    else next.delete(key);
    next.delete('page');
    setParams(next);
  }

  return <>
    <PageHeading section="Service desk" title={session?.role === 'requester' ? 'My tickets' : 'Tickets'} description="Search, filter, and follow the tickets you can access." />
    {noDepartment && <p className="inline-info mb-4">Your Support account has no department. Assigned tickets will appear here when an administrator provisions a department-linked account.</p>}
    <Section title="Ticket queue" description="Newest tickets first" action={<Refresh onClick={() => void result.refetch()} busy={result.isFetching} />}>
      <div className="filters">
        <form className="filters-primary" onSubmit={(event) => { event.preventDefault(); const value = new FormData(event.currentTarget).get('search'); setFilter('search', typeof value === 'string' ? value : ''); }}>
          <div className="field"><label htmlFor="ticket-search">Search tickets</label><input id="ticket-search" key={filters.search ?? ''} name="search" type="search" maxLength={200} defaultValue={filters.search} placeholder="Search ticket descriptions…" /></div>
          <Button type="submit" variant="outline"><Search size={16} /> Search</Button>
        </form>
        <div className="filter-grid">
          {filterOptions.map(({ key, label, options, busy }) => {
            const value = filters[key] ?? '';
            return <div className="field" key={key}>
              <label htmlFor={`filter-${key}`}>{label}</label><select id={`filter-${key}`} value={value} disabled={busy} onChange={(event) => setFilter(key, event.target.value)}>
                <option value="">{busy ? 'Loading…' : 'Any'}</option>
                {value && !options.some((option) => option.id === value) && <option value={value}>Selected value</option>}
                {options.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}
              </select>
            </div>;
          })}
        </div>
        {isFiltered && <Button className="mt-2" size="sm" variant="ghost" onClick={() => setParams({})}>Clear filters</Button>}
        {lookupError && <div className="mt-2"><ErrorNotice error={lookupError} retry={() => { void departments.refetch(); void categories.refetch(); void locations.refetch(); }} /></div>}
      </div>
      {result.isPending ? <Loading label="Loading tickets…" /> : result.isError ? <div className="section-body"><ErrorNotice error={result.error} retry={() => void result.refetch()} /></div>
        : rows.length ? <TicketTable tickets={rows} departments={departments.data} /> : <Empty title={isFiltered ? 'No matching tickets' : 'No tickets to show'} description={isFiltered ? 'Try a different search or filter.' : 'Tickets visible to your role will appear here.'}
          action={!isFiltered && !page && <Button asChild variant="outline" size="sm"><Link to="/tickets/new"><Plus size={15} /> Create a ticket</Link></Button>} />}
      {!result.isPending && !result.isError && <Pagination page={page} size={size} count={rows.length} busy={result.isFetching} hasNext={(result.data?.length ?? 0) > size} onChange={(next) => {
        const updated = new URLSearchParams(params); if (next) updated.set('page', String(next + 1)); else updated.delete('page'); setParams(updated);
      }} />}
    </Section>
  </>;
}
