import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import type { Ref, Role, Ticket } from '@/api/types';

export function cn(...inputs: ClassValue[]) { return twMerge(clsx(inputs)); }

export const roleName: Record<Role, string> = { admin: 'Administrator', support: 'IT Support', requester: 'Requester' };
export const getRole = (roles: string[]): Role | undefined =>
  (['admin', 'support', 'requester'] as const).find((role) => roles.includes(role));

export const lookup = (items: Ref[] | undefined, id: string | null | undefined, empty = '—') =>
  id ? items?.find((item) => item.id === id)?.name ?? 'Unknown' : empty;

const dateFormat = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short' });
export function formatDate(value?: string | null) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : dateFormat.format(date);
}

export const ticketRef = (id: string) => `#${id.slice(0, 8).toUpperCase()}`;
export function ticketTitle(ticket: Ticket) {
  const excerpt = ticket.description.trim().replace(/\s+/g, ' ');
  return excerpt.length > 112 ? `${excerpt.slice(0, 109).trimEnd()}…` : excerpt;
}

export const initials = (name: string) => name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
export const isUuid = (value: string) => /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value);
