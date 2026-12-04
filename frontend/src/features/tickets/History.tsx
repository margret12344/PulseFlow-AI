import { useQuery } from '@tanstack/react-query';
import { Clock3, GitBranch } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { api } from '@/api/endpoints';
import { pageParams } from '@/api/queries';
import type { Page, Ref } from '@/api/types';
import { Badge, Empty, ErrorNotice, Loading, Pagination, Refresh, Section } from '@/components/common';
import { formatDate, lookup } from '@/lib/utils';

const titles: Record<string, string> = {
  status_changed: 'Status changed', department_assigned: 'Department assigned', ticket_updated: 'Ticket details updated',
  ai_analysis_created: 'AI analysis recorded', ai_analysis_reviewed: 'Human review recorded',
};
const names: Record<string, string> = {
  status: 'Status', description: 'Description', location_id: 'Location', assigned_department_id: 'Department',
  category_id: 'Category', priority: 'Priority', decision: 'Decision', analysis_id: 'Analysis ID',
  resolved_at: 'Resolved at', predicted_category: 'Suggested category', predicted_priority: 'Suggested priority', had_errors: 'Analysis reported errors',
};

function HistorySection<T>({ id, name, title, empty, fetch, children }: {
  id: string; name: string; title: string; empty: string;
  fetch: (id: string, params: Page, signal: AbortSignal) => Promise<T[]>;
  children: (items: T[]) => ReactNode;
}) {
  const [page, setPage] = useState(0);
  const size = 10;
  const query = useQuery({ queryKey: ['ticket', id, name, page], queryFn: ({ signal }) => fetch(id, pageParams(page, size), signal) });
  const items = query.data?.slice(0, size) ?? [];
  return <Section title={title} description="Oldest records first" action={<Refresh busy={query.isFetching} onClick={() => void query.refetch()} />}>
    {query.isPending ? <Loading /> : query.isError ? <div className="section-body"><ErrorNotice error={query.error} retry={() => void query.refetch()} /></div>
      : <>
        {items.length ? <div className="section-body">{children(items)}</div> : <Empty title={empty} />}
        {(page > 0 || (query.data?.length ?? 0) > size) && <Pagination page={page} size={size} count={items.length} busy={query.isFetching} hasNext={(query.data?.length ?? 0) > size} onChange={setPage} />}
      </>}
  </Section>;
}

export function ActivityHistory({ id, departments, categories, locations }: { id: string; departments?: Ref[]; categories?: Ref[]; locations?: Ref[] }) {
  function display(field: string, value: unknown) {
    if (value == null) return '—';
    if (typeof value === 'boolean') return value ? 'Yes' : 'No';
    if (typeof value !== 'string') return typeof value === 'number' ? String(value) : JSON.stringify(value);
    if (field === 'resolved_at') return formatDate(value);
    const references = { assigned_department_id: departments, category_id: categories, location_id: locations };
    if (Object.hasOwn(references, field)) {
      const match = references[field as keyof typeof references]?.find((item) => item.id === value);
      return match?.name ?? value;
    }
    return value;
  }

  return <HistorySection id={id} name="activity" title="Ticket activity" empty="No audit events recorded" fetch={api.events}>{(items) =>
    <ol className="history-list">{items.map((event) => {
      const fields = [...new Set([...Object.keys(event.old_values ?? {}), ...Object.keys(event.new_values ?? {})])];
      return <li key={event.id}><span className="history-icon"><Clock3 size={17} /></span><div>
        <p className="text-sm font-semibold">{titles[event.event_type] ?? event.event_type.replaceAll('_', ' ')}</p>
        <time className="subtle" dateTime={event.created_at}>{formatDate(event.created_at)}</time>
        {fields.length > 0 && <details className="mt-1"><summary>View changes</summary><dl className="history-values">
          {fields.map((field) => <div key={field} className="text-sm"><dt className="font-medium">{names[field] ?? field.replaceAll('_', ' ')}</dt><dd className="wrap-text" dir="auto">
            {event.old_values && Object.hasOwn(event.old_values, field) && <><span className="subtle">Before: </span>{display(field, event.old_values[field])}<br /></>}
            <span className="subtle">After: </span>{display(field, event.new_values?.[field])}
          </dd></div>)}
        </dl></details>}
      </div></li>;
    })}</ol>
  }</HistorySection>;
}

export function AssignmentHistory({ id, departments }: { id: string; departments?: Ref[] }) {
  return <HistorySection id={id} name="assignments" title="Assignment history" empty="No department assignments recorded" fetch={api.assignments}>{(items) =>
    <ol className="history-list">{items.map((assignment) => <li key={assignment.id}>
      <span className="history-icon"><GitBranch size={17} /></span><div>
        <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">{lookup(departments, assignment.department_id)} <Badge value={assignment.ended_at ? 'Ended' : 'Active'} /></p>
        <p className="subtle">Assigned {formatDate(assignment.assigned_at)}{assignment.ended_at && ` · Ended ${formatDate(assignment.ended_at)}`}</p>
        {assignment.assigned_by && <p className="subtle wrap-text">Assigned by user <bdi className="mono">{assignment.assigned_by}</bdi></p>}
      </div>
    </li>)}</ol>
  }</HistorySection>;
}
