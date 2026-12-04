import { ApiError, client } from './client';
import type {
  Analysis, AnalysisDetail, Assignment, Category, Department, Location, Page, Review,
  ReviewInput, Ticket, TicketEvent, TicketFilters, TicketInput, TicketStatus, User, UserCreate,
} from './types';

const data = <T>(request: Promise<{ data: T }>) => request.then((response) => response.data);
const ticketPath = (id: string) => `/tickets/${encodeURIComponent(id)}`;

async function allReference<T>(path: string, signal: AbortSignal) {
  const items: T[] = [];
  const limit = 100;
  for (let offset = 0; ; offset += limit) {
    const page = await data(client.get<T[]>(path, { params: { offset, limit }, signal }));
    items.push(...page);
    if (page.length < limit) return items;
  }
}

export const api = {
  login: (email: string, password: string, signal: AbortSignal) => data(client.post<{
    access_token: string; token_type: 'bearer';
  }>('/auth/token', new URLSearchParams({ username: email, password }), {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, signal,
  })),
  identity: async (token: string, signal: AbortSignal) => {
    const config = { headers: { Authorization: `Bearer ${token}` }, signal };
    const [user, { roles }] = await Promise.all([
      data(client.get<User>('/users/me', config)),
      data(client.get<{ roles: string[] }>('/users/me/roles', config)),
    ]);
    return { user, roles };
  },
  departments: (signal: AbortSignal) => data(client.get<Department[]>('/departments', { signal })),
  categories: (signal: AbortSignal) => allReference<Category>('/categories', signal),
  locations: (signal: AbortSignal) => allReference<Location>('/locations', signal),
  tickets: (params: Page & TicketFilters, signal: AbortSignal) => data(client.get<Ticket[]>('/tickets', { params, signal })),
  ticket: (id: string, signal: AbortSignal) => data(client.get<Ticket>(ticketPath(id), { signal })),
  createTicket: (input: TicketInput) => data(client.post<Ticket>('/tickets', input)),
  updateTicket: (id: string, input: Partial<TicketInput>) => data(client.patch<Ticket>(ticketPath(id), input)),
  changeStatus: (id: string, status: TicketStatus) => data(client.patch<Ticket>(`${ticketPath(id)}/status`, { status })),
  assign: (id: string, department_id: string) => data(client.post<Ticket>(`${ticketPath(id)}/assignments`, { department_id })),
  events: (id: string, params: Page, signal: AbortSignal) => data(client.get<TicketEvent[]>(`${ticketPath(id)}/events`, { params, signal })),
  assignments: (id: string, params: Page, signal: AbortSignal) => data(client.get<Assignment[]>(`${ticketPath(id)}/assignments`, { params, signal })),
  users: (params: Page, signal: AbortSignal) => data(client.get<User[]>('/users', { params, signal })),
  createUser: (input: UserCreate) => data(client.post<User>('/users', input)),
  changeActive: (id: string, is_active: boolean) => data(client.patch<User>(`/users/${encodeURIComponent(id)}/active`, { is_active })),
  analysis: async (id: string, signal: AbortSignal) => {
    try {
      return await data(client.get<AnalysisDetail>(`${ticketPath(id)}/analysis`, { signal }));
    } catch (error) {
      if (error instanceof ApiError && error.status === 404 && error.message === 'No AI analysis is available for this ticket yet.') return null;
      throw error;
    }
  },
  queueAnalysis: (id: string) => data(client.post<{ ticket_id: string; status: 'queued' }>(`${ticketPath(id)}/analysis`)),
  pendingAnalyses: (params: Page, signal: AbortSignal) => data(client.get<Analysis[]>('/analyses/pending', { params, signal })),
  review: (id: string, input: ReviewInput) => data(client.post<Review>(`/analyses/${encodeURIComponent(id)}/review`, input)),
};
