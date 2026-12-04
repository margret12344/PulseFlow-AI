import { useQuery } from '@tanstack/react-query';
import { ArrowRight, CircleCheck, ClipboardList, Clock3, Inbox, Plus } from 'lucide-react';
import { Link } from 'react-router-dom';
import { ticketsQuery, useDepartments } from '@/api/queries';
import { Empty, ErrorNotice, Loading, PageHeading, Refresh, Section } from '@/components/common';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/features/auth/session';
import { TicketTable } from '@/features/tickets/TicketTable';
import { lookup, roleName } from '@/lib/utils';

const roleCopy = {
  admin: { title: 'Service desk overview', description: 'Monitor hospital IT requests and coordinate triage across departments.', queue: 'All tickets' },
  support: { title: 'Support overview', description: 'Work through tickets assigned to your department and review AI suggestions.', queue: 'Department tickets' },
  requester: { title: 'My service desk', description: 'Report an issue and follow the progress of your requests.', queue: 'My tickets' },
};

export function Dashboard() {
  const { session } = useAuth();
  const recent = useQuery(ticketsQuery({ offset: 0, limit: 20 }));
  const departments = useDepartments();
  if (!session) return null;
  const { role, user } = session;
  const copy = roleCopy[role];
  const rows = recent.data;
  const metrics = rows && [
    { label: 'Recent tickets', value: rows.length, icon: ClipboardList },
    { label: 'Open or assigned', value: rows.filter(({ status }) => status === 'Open' || status === 'Assigned').length, icon: Inbox },
    { label: 'In progress', value: rows.filter(({ status }) => status === 'In Progress').length, icon: Clock3 },
    { label: 'Resolved or closed', value: rows.filter(({ status }) => status === 'Resolved' || status === 'Closed').length, icon: CircleCheck },
  ];

  return <>
    <PageHeading section={`${roleName[role]} workspace`} title={copy.title} description={copy.description} action={<Refresh busy={recent.isFetching} onClick={() => void recent.refetch()} />} />
    <div className="stack">
      <section className="dashboard-hero" aria-label="Workspace introduction">
        <div><div className="eyebrow">{role === 'support' ? 'Department queue' : 'Hospital operations'}</div><h2>Welcome, <bdi>{user.full_name}</bdi></h2><p>{role === 'support' && !user.department_id ? 'No department is assigned to your account. Department tickets are not visible until you have a department-linked account.' : role === 'support' ? `Working queue: ${lookup(departments.data, user.department_id)}.` : 'Your central workspace for hospital IT incidents and service requests.'}</p></div>
        {role === 'requester' ? <Button asChild><Link to="/tickets/new"><Plus size={17} /> Report an issue</Link></Button> : <Button asChild variant="outline"><Link to="/tickets">Open ticket queue <ArrowRight size={16} /></Link></Button>}
      </section>
      {recent.isPending ? <div className="surface"><Loading label="Loading overview…" /></div> : recent.isError ? <ErrorNotice error={recent.error} retry={() => void recent.refetch()} /> : metrics && <section aria-label="Recent ticket counts">
        <p className="subtle mb-2">Counts reflect up to 20 of your most recent visible tickets.</p>
        <div className="dashboard-summary">{metrics.map(({ label, value, icon: Icon }) => <article className="surface metric" key={label}><span className="metric-icon"><Icon size={19} /></span><strong>{value}</strong><span>{label}</span></article>)}</div>
      </section>}
      {rows && !recent.isError && <Section title="Recent tickets" description={copy.queue} action={<Button asChild size="sm" variant="outline"><Link to="/tickets">View tickets <ArrowRight size={15} /></Link></Button>}>
        {rows.length ? <TicketTable tickets={rows.slice(0, 6)} compact /> : <Empty title="No recent tickets" description="New visible tickets will appear in this workspace." />}
      </Section>}
    </div>
  </>;
}
