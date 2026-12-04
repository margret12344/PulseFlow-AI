import { queryOptions, useQuery, type QueryClient } from '@tanstack/react-query';
import { api } from './endpoints';
import type { Page, Ticket, TicketFilters } from './types';

const lookups = {
  departments: queryOptions({ queryKey: ['reference', 'departments'], queryFn: ({ signal }) => api.departments(signal), staleTime: 5 * 60_000 }),
  categories: queryOptions({ queryKey: ['reference', 'categories'], queryFn: ({ signal }) => api.categories(signal), staleTime: 5 * 60_000 }),
  locations: queryOptions({ queryKey: ['reference', 'locations'], queryFn: ({ signal }) => api.locations(signal), staleTime: 5 * 60_000 }),
};

export const useDepartments = () => useQuery(lookups.departments);
export const useCategories = () => useQuery(lookups.categories);
export const useLocations = () => useQuery(lookups.locations);
export const ticketQuery = (id: string) => queryOptions({ queryKey: ['ticket', id], queryFn: ({ signal }) => api.ticket(id, signal) });
export const ticketsQuery = (params: Page & TicketFilters) => queryOptions({ queryKey: ['tickets', params], queryFn: ({ signal }) => api.tickets(params, signal) });
export const pageParams = (page: number, size: number) => ({ offset: page * size, limit: size + 1 });

export function syncTicket(cache: QueryClient, ticket: Ticket) {
  cache.setQueryData(ticketQuery(ticket.id).queryKey, ticket);
  void cache.invalidateQueries({ queryKey: ['tickets'] });
  void cache.invalidateQueries({ queryKey: ['ticket', ticket.id, 'activity'] });
  void cache.invalidateQueries({ queryKey: ['ticket', ticket.id, 'assignments'] });
  void cache.invalidateQueries({ queryKey: ['analyses'] });
}
