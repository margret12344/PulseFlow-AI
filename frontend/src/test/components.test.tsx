import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { Badge, Pagination } from '@/components/common';
import { allowedStatuses, canAssignTicket, canEditTicket } from '@/features/tickets/rules';

it('exposes status text and page controls with or without more rows', async () => {
  const user = userEvent.setup();
  const change = vi.fn();
  const { rerender } = render(<><Badge value="In Progress" /><Pagination page={0} size={20} count={20} hasNext onChange={change} /></>);
  expect(screen.getByText('In Progress')).toBeVisible();
  expect(screen.getByText('1–20 shown')).toBeVisible();
  expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled();
  await user.click(screen.getByRole('button', { name: 'Next' }));
  expect(change).toHaveBeenCalledWith(1);
  rerender(<Pagination page={1} size={20} count={2} hasNext={false} onChange={change} />);
  expect(screen.getByText('21–22 shown')).toBeVisible();
  expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
});

it('preserves the backend transition and edit restrictions', () => {
  expect(allowedStatuses('Assigned')).toEqual(['In Progress']);
  expect(allowedStatuses('Resolved')).toEqual(['Closed', 'Open']);
  expect(allowedStatuses('Closed')).toEqual([]);
  expect(allowedStatuses('toString')).toEqual([]);
  expect(canEditTicket('requester', 'Open')).toBe(true);
  expect(canEditTicket('requester', 'Assigned')).toBe(false);
  expect(canEditTicket('support', 'Closed')).toBe(false);
  expect(canAssignTicket('support', 'Open')).toBe(false);
  expect(canAssignTicket('admin', 'Assigned')).toBe(true);
});
