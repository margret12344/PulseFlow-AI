import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, Building2, Pencil } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useLocation, useParams } from 'react-router-dom';
import { ApiError } from '@/api/client';
import { api } from '@/api/endpoints';
import { syncTicket, ticketQuery, useCategories, useDepartments, useLocations } from '@/api/queries';
import type { Department, Role, Ticket, TicketStatus } from '@/api/types';
import { Badge, ErrorNotice, Field, Loading, PageHeading, Section, useFeedback } from '@/components/common';
import { Confirm } from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/features/auth/session';
import { AnalysisPanel } from '@/features/reviews/AnalysisPanel';
import { formatDate, isUuid, lookup, ticketRef, ticketTitle } from '@/lib/utils';
import { Unavailable } from '@/routes';
import { ActivityHistory, AssignmentHistory } from './History';
import { TicketForm } from './TicketForm';
import { allowedStatuses, canAssignTicket, canEditTicket, isEditor, statusAction } from './rules';

function TicketActions({ role, ticket, departments }: { role: Role; ticket: Ticket; departments?: Department[] }) {
  const cache = useQueryClient();
  const notify = useFeedback();
  const [department, setDepartment] = useState('');
  const transitions = isEditor(role) ? allowedStatuses(ticket.status) : [];
  const canAssign = canAssignTicket(role, ticket.status);
  const mutation = useMutation({
    mutationFn: (action: { type: 'status'; status: TicketStatus } | { type: 'assignment'; department: string }) => action.type === 'status'
      ? api.changeStatus(ticket.id, action.status) : api.assign(ticket.id, action.department),
    onSuccess: (updated, action) => {
      syncTicket(cache, updated);
      notify(action.type === 'status' ? `Ticket status updated to ${updated.status}.` : 'Department assignment saved.');
      if (action.type === 'assignment') setDepartment('');
    },
    onError: (error) => {
      if (error instanceof ApiError && [404, 409].includes(error.status ?? 0)) void cache.invalidateQueries({ queryKey: ticketQuery(ticket.id).queryKey, exact: true });
    },
  });

  if (!transitions.length && !canAssign) return null;
  return <Section title="Ticket actions" description="Update workflow or route to a department.">
    <div className="section-body stack">
      {transitions.length > 0 && <div className="flex flex-wrap gap-2">
        {transitions.map((status) => {
          const action = statusAction[status];
          const run = () => mutation.mutate({ type: 'status', status });
          return status === 'Closed' ? <Confirm key={status} trigger={<Button disabled={mutation.isPending} variant="outline">{action}</Button>}
            title="Close this ticket?" description="Closed tickets cannot be edited, reopened, or reviewed." action={action} destructive onConfirm={run} />
            : <Button key={status} variant="outline" disabled={mutation.isPending} onClick={run}><ArrowRight size={16} /> {action}</Button>;
        })}
      </div>}
      {canAssign && <form className="form-grid" onSubmit={(event) => { event.preventDefault(); if (department) mutation.mutate({ type: 'assignment', department }); }}>
        <Field id="assign-department" label="Assign department">
          <select id="assign-department" value={department} disabled={!departments?.length || mutation.isPending} onChange={(event) => setDepartment(event.target.value)}>
            <option value="">{departments?.length ? 'Choose a department' : 'No departments available'}</option>
            {departments?.map(({ id, name }) => <option key={id} value={id} disabled={ticket.status === 'Assigned' && ticket.assigned_department_id === id}>{name}</option>)}
          </select>
        </Field>
        <Button className="justify-self-start" type="submit" disabled={!department || mutation.isPending}><Building2 size={16} /> {mutation.isPending ? 'Saving…' : 'Assign ticket'}</Button>
      </form>}
      <ErrorNotice error={mutation.error} />
    </div>
  </Section>;
}

function DetailContent({ ticket, role }: { ticket: Ticket; role: Role }) {
  const [edit, setEdit] = useState(false);
  const { hash } = useLocation();
  const departments = useDepartments();
  const categories = useCategories();
  const locations = useLocations();
  const editable = canEditTicket(role, ticket.status);
  const lookupError = departments.error ?? categories.error ?? locations.error;
  useEffect(() => {
    if (hash === '#ai-analysis') document.getElementById('ai-analysis')?.scrollIntoView?.();
  }, [hash]);
  return <>
    <PageHeading back={{ to: '/tickets', label: 'Back to tickets' }} title={ticketTitle(ticket)} description={`Ticket ${ticketRef(ticket.id)}`} action={<Badge value={ticket.status} />} />
    {lookupError && <div className="mb-4"><ErrorNotice error={lookupError} retry={() => { void departments.refetch(); void categories.refetch(); void locations.refetch(); }} /></div>}
    <div className="split">
      <div className="stack">
        <Section title="Issue description" action={editable && !edit && <Button size="sm" variant="outline" onClick={() => setEdit(true)}><Pencil size={15} /> Edit ticket</Button>}>
          <div className="section-body">{editable && edit ? <TicketForm ticket={ticket} onDone={() => setEdit(false)} /> : <p className="wrap-text text-sm leading-relaxed" dir="auto">{ticket.description}</p>}</div>
        </Section>
        <ActivityHistory id={ticket.id} departments={departments.data} categories={categories.data} locations={locations.data} />
        {isEditor(role) && <AnalysisPanel ticket={ticket} categories={categories.data} />}
      </div>
      <div className="stack">
        <Section title="Ticket details"><dl className="section-body detail-facts">
          <div><dt>Ticket ID</dt><dd className="mono" dir="ltr">{ticket.id}</dd></div>
          <div><dt>Status</dt><dd><Badge value={ticket.status} /></dd></div>
          <div><dt>Priority</dt><dd><Badge value={ticket.priority} /></dd></div>
          <div><dt>Category</dt><dd>{lookup(categories.data, ticket.category_id, 'Uncategorized')}</dd></div>
          <div><dt>Location</dt><dd>{lookup(locations.data, ticket.location_id, 'Not specified')}</dd></div>
          <div><dt>Department</dt><dd>{lookup(departments.data, ticket.assigned_department_id, 'Unassigned')}</dd></div>
          <div><dt>Created</dt><dd>{formatDate(ticket.created_at)}</dd></div>
          <div><dt>Resolved</dt><dd>{formatDate(ticket.resolved_at)}</dd></div>
        </dl></Section>
        <TicketActions role={role} ticket={ticket} departments={departments.data} />
        <AssignmentHistory id={ticket.id} departments={departments.data} />
      </div>
    </div>
  </>;
}

export function TicketDetail() {
  const { session } = useAuth();
  const { id = '' } = useParams();
  const valid = isUuid(id);
  const query = useQuery({ ...ticketQuery(id), enabled: valid, staleTime: 0 });
  if (!valid) return <Unavailable title="Ticket not found" description="This ticket link is invalid." />;
  if (query.isPending) return <Loading label="Loading ticket…" />;
  if (query.isError) {
    if (query.error instanceof ApiError && query.error.status === 404) return <Unavailable title="Ticket not found" description="This ticket does not exist or is outside your workspace." />;
    return <ErrorNotice error={query.error} retry={() => void query.refetch()} />;
  }
  return session ? <DetailContent key={id} role={session.role} ticket={query.data} /> : null;
}
