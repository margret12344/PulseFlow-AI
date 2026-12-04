import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FeedbackProvider } from '@/components/common';
import { AuthProvider } from '@/features/auth/session';
import { ApiError } from '@/api/client';
import { App } from './App';
import './index.css';

const client = new QueryClient({ defaultOptions: { queries: {
  staleTime: 20_000,
  retry: (count, error) => count < 1 && (!(error instanceof ApiError) || !error.status || error.status >= 500),
} } });

createRoot(document.getElementById('root')!).render(<StrictMode>
  <QueryClientProvider client={client}><AuthProvider><BrowserRouter><FeedbackProvider><App /></FeedbackProvider></BrowserRouter></AuthProvider></QueryClientProvider>
</StrictMode>);
