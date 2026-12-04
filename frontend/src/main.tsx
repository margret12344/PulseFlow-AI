import { StrictMode, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '@/components/common';
import { AuthProvider, useAuth } from '@/features/auth/session';
import { ApiError } from '@/api/client';
import { App } from './App';
import './index.css';

function Workspace() {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: {
    staleTime: 20_000,
    retry: (count, error) => count < 1 && (!(error instanceof ApiError) || !error.status || error.status >= 500),
  } } }));
  return <QueryClientProvider client={client}><FeedbackProvider><App /></FeedbackProvider></QueryClientProvider>;
}

function SessionWorkspace() {
  const { session } = useAuth();
  // Each sign-in gets its own cache. A late mutation from another session
  // cannot populate the new workspace with an old response.
  return <Workspace key={session ? `${session.user.id}:${session.expiresAt}` : 'guest'} />;
}

createRoot(document.getElementById('root')!).render(<StrictMode>
  <AuthProvider><BrowserRouter><SessionWorkspace /></BrowserRouter></AuthProvider>
</StrictMode>);
