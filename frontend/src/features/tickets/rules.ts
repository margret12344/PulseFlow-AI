import { z } from 'zod';
import type { Role, TicketStatus } from '@/api/types';
import { isUuid } from '@/lib/utils';

const transitions: Record<TicketStatus, TicketStatus[]> = {
  Open: ['In Progress'], Assigned: ['In Progress'], 'In Progress': ['Resolved'], Resolved: ['Closed', 'Open'], Closed: [],
};

export const isEditor = (role: Role) => role === 'admin' || role === 'support';
export const allowedStatuses = (status: string) => Object.hasOwn(transitions, status) ? transitions[status as TicketStatus] : [];
export const canEditTicket = (role: Role, status: string) => status !== 'Closed' && (isEditor(role) || status === 'Open');
export const canAssignTicket = (role: Role, status: string) => role === 'admin' && (status === 'Open' || status === 'Assigned');
export const statusAction: Record<TicketStatus, string> = {
  Open: 'Reopen ticket', Assigned: 'Assign', 'In Progress': 'Start work', Resolved: 'Mark resolved', Closed: 'Close ticket',
};

export const optionalId = z.string().refine((value) => !value || isUuid(value), 'Select a valid option.');
export const ticketFormSchema = z.object({
  description: z.string().trim().min(1, 'Describe the issue before continuing.').max(10_000, 'Use 10,000 characters or fewer.'),
  location_id: optionalId,
});
