import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AxiosError } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '@/App';
import { ApiError, client, tokenStore } from '@/api/client';
import { api } from '@/api/endpoints';
import type { Role, Ticket } from '@/api/types';
import { FeedbackProvider } from '@/components/common';
import { AuthProvider } from '@/features/auth/session';

const ticket: Ticket = {
  id: '24417d4f-827d-4eec-898e-f332ecba3c64', description: 'Label printer is offline', status: 'Open',
  priority: null, category_id: null, location_id: null, assigned_department_id: null,
  created_at: '2026-01-01T00:00:00Z', resolved_at: null,
};
const token = (seconds = 600) => `fixture.${btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + seconds }))}.signature`;

function setup(path = '/') {
  const query = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } });
  const user = userEvent.setup();
  render(<QueryClientProvider client={query}><AuthProvider><MemoryRouter initialEntries={[path]}><FeedbackProvider><App /></FeedbackProvider></MemoryRouter></AuthProvider></QueryClientProvider>);
  const submitLogin = async () => {
    await user.type(screen.getByLabelText('Email address'), 'staff@example.test');
    await user.type(screen.getByLabelText('Password', { selector: 'input' }), 'fixture-password');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));
  };
  return { user, submitLogin };
}

function mockIdentity(roles: string[] = ['requester'], active = true) {
  return vi.spyOn(api, 'identity').mockResolvedValue({
    user: { id: 'staff', email: 'staff@example.test', full_name: 'Test Staff', department_id: null, is_active: active }, roles,
  });
}

beforeEach(() => {
  vi.spyOn(api, 'login').mockResolvedValue({ access_token: token(), token_type: 'bearer' });
  vi.spyOn(api, 'tickets').mockResolvedValue([]);
  vi.spyOn(api, 'ticket').mockResolvedValue(ticket);
  vi.spyOn(api, 'departments').mockResolvedValue([]);
  vi.spyOn(api, 'categories').mockResolvedValue([]);
  vi.spyOn(api, 'locations').mockResolvedValue([]);
  vi.spyOn(api, 'assignments').mockResolvedValue([]);
  vi.spyOn(api, 'events').mockResolvedValue([]);
});

afterEach(() => { tokenStore.clear(); });

describe('authentication and navigation', () => {
  it('validates login and resumes a private deep link after signing in', async () => {
    const identity = mockIdentity();
    const { user, submitLogin } = setup(`/tickets/${ticket.id}`);
    expect(await screen.findByRole('heading', { name: 'Sign in to PulseFlow AI' })).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText('Enter your email address.')).toBeVisible();
    expect(api.login).not.toHaveBeenCalled();
    await submitLogin();
    expect(await screen.findByRole('heading', { name: ticket.description })).toBeVisible();
    expect(identity).toHaveBeenCalledWith(expect.stringMatching(/^fixture\./), expect.any(AbortSignal));
    expect(screen.getByRole('button', { name: 'Edit ticket' })).toBeVisible();
    expect(screen.queryByText('AI analysis')).not.toBeInTheDocument();
  });

  it.each<{ role: Role; visible: string[]; hidden: string[] }>([
    { role: 'admin', visible: ['AI review', 'Users', 'Reference data'], hidden: [] },
    { role: 'support', visible: ['AI review'], hidden: ['Users', 'Reference data'] },
    { role: 'requester', visible: [], hidden: ['AI review', 'Users', 'Reference data'] },
  ])('shows the $role navigation', async ({ role, visible, hidden }) => {
    mockIdentity([role]);
    const { submitLogin } = setup();
    await submitLogin();
    await screen.findByRole('navigation', { name: 'Main navigation' });
    for (const name of visible) expect(screen.getByRole('link', { name })).toBeVisible();
    for (const name of hidden) expect(screen.queryByRole('link', { name })).not.toBeInTheDocument();
  });

  it('rejects a restricted URL and can sign out', async () => {
    mockIdentity();
    const { user, submitLogin } = setup('/users');
    await submitLogin();
    expect(await screen.findByRole('heading', { name: 'Access restricted' })).toBeVisible();
    await user.click(screen.getByLabelText('Account menu'));
    await user.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(await screen.findByRole('heading', { name: 'Sign in to PulseFlow AI' })).toBeVisible();
  });

  it('rejects an inactive profile returned during sign-in', async () => {
    mockIdentity(['requester'], false);
    const { submitLogin } = setup();
    await submitLogin();
    expect(await screen.findByRole('alert')).toHaveTextContent('does not have access');
    expect(screen.getByLabelText('Password', { selector: 'input' })).toHaveValue('');
  });

  it('ends a session when it expires while the tab is inactive', async () => {
    const realNow = Date.now();
    mockIdentity();
    const { submitLogin } = setup();
    await submitLogin();
    await screen.findByRole('heading', { name: 'My service desk' });
    vi.spyOn(Date, 'now').mockReturnValue(realNow + 601_000);
    act(() => { window.dispatchEvent(new Event('focus')); });
    expect(await screen.findByText('Your session ended. Sign in to continue.')).toBeVisible();
  });

  it('ends the current session on an authenticated API 401', async () => {
    mockIdentity();
    const { submitLogin } = setup();
    await submitLogin();
    await screen.findByRole('heading', { name: 'My service desk' });
    const original = client.defaults.adapter;
    client.defaults.adapter = async (config) => { throw new AxiosError('Unauthorized', undefined, config, undefined, {
      data: { detail: 'Could not validate credentials.' }, status: 401, statusText: 'Unauthorized', headers: {}, config,
    }); };
    try { await act(async () => { await expect(client.get('/users/me')).rejects.toMatchObject({ status: 401 }); }); }
    finally { client.defaults.adapter = original; }
    expect(await screen.findByText('Your session ended. Sign in to continue.')).toBeVisible();
  });
});

describe('ticket forms and errors', () => {
  it('validates required content, trims it, sends null location and opens the created ticket', async () => {
    mockIdentity();
    const create = vi.spyOn(api, 'createTicket').mockResolvedValue(ticket);
    const { user, submitLogin } = setup('/tickets/new');
    await submitLogin();
    await screen.findByRole('heading', { name: 'New ticket' });
    await user.click(screen.getByRole('button', { name: 'Submit ticket' }));
    expect(await screen.findByText('Describe the issue before continuing.')).toBeVisible();
    expect(create).not.toHaveBeenCalled();
    await user.type(screen.getByLabelText('Issue description'), `  ${ticket.description}  `);
    await user.click(screen.getByRole('button', { name: 'Submit ticket' }));
    await screen.findByRole('heading', { name: ticket.description });
    expect(create).toHaveBeenCalledWith({ description: ticket.description, location_id: null });
  });

  it('shows a service failure and retries the ticket list', async () => {
    mockIdentity();
    vi.mocked(api.tickets).mockRejectedValueOnce(new ApiError('The service is temporarily unavailable.', 503)).mockResolvedValueOnce([ticket]);
    const { user, submitLogin } = setup('/tickets');
    await submitLogin();
    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable');
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(screen.getByRole('link', { name: ticket.description })).toBeVisible());
  });

  it('does not include credential fields from a validation response', async () => {
    const original = client.defaults.adapter;
    client.defaults.adapter = async (config) => {
      throw new AxiosError('Validation', undefined, config, undefined, {
        data: { detail: [{ loc: ['body', 'password'], input: 'private-value' }] },
        status: 422, statusText: 'Validation', headers: {}, config,
      });
    };
    try {
      await expect(client.post('/users')).rejects.toEqual(new ApiError('Some fields are invalid. Check your entries and try again.', 422));
      await expect(client.post('/users')).rejects.not.toHaveProperty('response');
    } finally { client.defaults.adapter = original; }
  });
});
