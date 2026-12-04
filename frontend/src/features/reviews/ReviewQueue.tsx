import { useQuery } from '@tanstack/react-query';
import { ArrowUpRight } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '@/api/endpoints';
import { pageParams, useCategories } from '@/api/queries';
import { Badge, Empty, ErrorNotice, Loading, PageHeading, Pagination, Refresh, Section } from '@/components/common';
import { useAuth } from '@/features/auth/session';
import { formatDate, lookup, ticketRef } from '@/lib/utils';

export function ReviewQueue() {
  const [page, setPage] = useState(0);
  const size = 15;
  const { session } = useAuth();
  const categories = useCategories();
  const query = useQuery({ queryKey: ['analyses', page], queryFn: ({ signal }) => api.pendingAnalyses(pageParams(page, size), signal), staleTime: 0 });
  const rows = query.data?.slice(0, size) ?? [];
  return <>
    <PageHeading section="Triage" title="AI review queue" description="Review the latest unreviewed suggestions for eligible tickets in your workspace." />
    {session?.role === 'support' && !session.user.department_id && <p className="inline-info mb-4">No department is assigned to your account. Your review queue is empty.</p>}
    <Section title="Pending human review" description="Newest analyses first" action={<Refresh busy={query.isFetching} onClick={() => void query.refetch()} />}>
      {categories.isError && <div className="section-body"><ErrorNotice error={categories.error} retry={() => void categories.refetch()} /></div>}
      {query.isPending ? <Loading label="Loading review queue…" /> : query.isError ? <div className="section-body"><ErrorNotice error={query.error} retry={() => void query.refetch()} /></div>
        : rows.length ? <div className="table-scroll" tabIndex={0} role="region" aria-label="Pending AI reviews">
          <table className="data-table" aria-label="Pending analyses">
            <thead><tr><th scope="col">Ticket</th><th scope="col">Suggested category</th><th scope="col">Suggested priority</th><th scope="col">Analysis recorded</th><th scope="col">Review</th></tr></thead>
            <tbody>{rows.map((analysis) => <tr key={analysis.id}>
              <td className="mono"><Link className="text-link" to={`/tickets/${analysis.ticket_id}#ai-analysis`}>{ticketRef(analysis.ticket_id)}</Link></td>
              <td>{lookup(categories.data, analysis.predicted_category_id)}</td><td><Badge value={analysis.predicted_priority} /></td>
              <td><time dateTime={analysis.created_at}>{formatDate(analysis.created_at)}</time></td>
              <td><Link className="text-link inline-flex items-center gap-1 whitespace-nowrap" to={`/tickets/${analysis.ticket_id}#ai-analysis`} aria-label={`Review ${ticketRef(analysis.ticket_id)}`}>Open ticket <ArrowUpRight size={15} /></Link></td>
            </tr>)}</tbody>
          </table>
        </div> : <Empty title="No analyses awaiting review" description="Unreviewed suggestions for visible, non-closed tickets will appear here." />}
      {!query.isPending && !query.isError && <Pagination page={page} size={size} count={rows.length} hasNext={(query.data?.length ?? 0) > size} busy={query.isFetching} onChange={setPage} />}
    </Section>
  </>;
}
