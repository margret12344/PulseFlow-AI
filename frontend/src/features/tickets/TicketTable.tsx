import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { Ref, Ticket } from '@/api/types';
import { Badge } from '@/components/common';
import { formatDate, lookup, ticketRef, ticketTitle } from '@/lib/utils';

export function TicketTable({ tickets, departments, compact = false }: { tickets: Ticket[]; departments?: Ref[]; compact?: boolean }) {
  return <div className="table-scroll" tabIndex={0} role="region" aria-label="Ticket results">
    <table className="data-table ticket-table" aria-label="Tickets">
      <thead><tr><th scope="col">Ticket</th><th scope="col">Status</th><th scope="col">Priority</th>{!compact && <th scope="col">Department</th>}<th scope="col">Created</th><th scope="col"><span className="sr-only">Open ticket</span></th></tr></thead>
      <tbody>{tickets.map((ticket) => <tr key={ticket.id}>
        <td><p className="mono subtle" dir="ltr">{ticketRef(ticket.id)}</p><Link className="table-row-link" to={`/tickets/${ticket.id}`} dir="auto">{ticketTitle(ticket)}</Link></td>
        <td data-label="Status"><Badge value={ticket.status} /></td>
        <td data-label="Priority"><Badge value={ticket.priority} /></td>
        {!compact && <td data-label="Department">{lookup(departments, ticket.assigned_department_id, 'Unassigned')}</td>}
        <td data-label="Created"><time dateTime={ticket.created_at}>{formatDate(ticket.created_at)}</time></td>
        <td><Link to={`/tickets/${ticket.id}`} className="inline-flex rounded p-1.5 text-primary" aria-label={`Open ticket ${ticketRef(ticket.id)}`}><ArrowUpRight size={17} /></Link></td>
      </tr>)}</tbody>
    </table>
  </div>;
}
