import { AlertCircle, ArrowLeft, ArrowRight, CircleCheck, Inbox, LoaderCircle, RefreshCw } from 'lucide-react';
import { createContext, useCallback, useContext, useEffect, useId, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { toApiError } from '@/api/client';
import { Button } from './ui/button';

export function PageHeading({ section, title, description, action, back }: {
  section?: string; title: string; description?: string; action?: ReactNode; back?: { to: string; label: string };
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { heading.current?.focus({ preventScroll: true }); }, []);
  return <header className="page-heading">
    <div className="min-w-0">
      {back ? <Link className="back-link" to={back.to}><ArrowLeft size={15} /> {back.label}</Link> : section && <p className="eyebrow">{section}</p>}
      <h1 ref={heading} tabIndex={-1} dir="auto">{title}</h1>
      {description && <p className="page-description">{description}</p>}
    </div>
    {action && <div className="page-actions">{action}</div>}
  </header>;
}

export function Section({ title, description, action, children, className = '' }: {
  title: string; description?: string; action?: ReactNode; children: ReactNode; className?: string;
}) {
  const id = useId();
  return <section className={`surface ${className}`} aria-labelledby={id}>
    <div className="section-header">
      <div><h2 id={id}>{title}</h2>{description && <p>{description}</p>}</div>
      {action}
    </div>
    {children}
  </section>;
}

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return <div className="loading-state" role="status"><LoaderCircle className="spin" size={19} /> {label}</div>;
}

export function ErrorNotice({ error, retry }: { error: unknown; retry?: () => void }) {
  if (!error) return null;
  return <div className="error-notice" role="alert">
    <AlertCircle size={18} className="shrink-0" /> <span>{toApiError(error).message}</span>
    {retry && <Button size="sm" variant="outline" onClick={retry}>Try again</Button>}
  </div>;
}

export function Empty({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="empty-state"><span className="empty-icon"><Inbox size={22} /></span>
    <p className="font-semibold">{title}</p>{description && <p className="text-sm text-muted-foreground">{description}</p>}{action}
  </div>;
}

const tones: Record<string, string> = {
  Open: 'info', Assigned: 'purple', 'In Progress': 'warning', Resolved: 'good', Closed: 'neutral',
  Low: 'neutral', Medium: 'info', High: 'warning', Critical: 'danger',
  Active: 'good', Inactive: 'neutral', approved: 'good', corrected: 'info', rejected: 'neutral',
};

export function Badge({ value, fallback = 'Not set' }: { value?: string | null; fallback?: string }) {
  return <span className={`badge badge-${tones[value ?? ''] ?? 'neutral'}`}><span aria-hidden="true" />{value || fallback}</span>;
}

export function Pagination({ page, size, count, hasNext, onChange, busy }: {
  page: number; size: number; count: number; hasNext: boolean; onChange: (page: number) => void; busy?: boolean;
}) {
  return <nav className="pagination" aria-label="Pagination">
    <p>{count ? `${page * size + 1}–${page * size + count} shown` : '0 shown'} <span>· Page {page + 1}</span></p>
    <div className="flex gap-2">
      <Button size="sm" variant="outline" disabled={!page || busy} onClick={() => onChange(page - 1)}><ArrowLeft size={15} /> Previous</Button>
      <Button size="sm" variant="outline" disabled={!hasNext || busy} onClick={() => onChange(page + 1)}>Next <ArrowRight size={15} /></Button>
    </div>
  </nav>;
}

export function Refresh({ onClick, busy }: { onClick: () => void; busy?: boolean }) {
  return <Button variant="outline" size="sm" onClick={onClick} disabled={busy}><RefreshCw size={15} className={busy ? 'spin' : ''} /> Refresh</Button>;
}

export function Field({ id, label, hint, error, children }: { id: string; label: string; hint?: string; error?: string; children: ReactNode }) {
  return <div className="field"><label htmlFor={id}>{label}</label>{children}
    {error ? <p id={`${id}-help`} className="field-error">{error}</p> : hint && <p id={`${id}-help`} className="field-hint">{hint}</p>}
  </div>;
}

const Feedback = createContext<(message: string) => void>(() => undefined);
export const useFeedback = () => useContext(Feedback);

export function FeedbackProvider({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState('');
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const notify = useCallback((text: string) => {
    clearTimeout(timer.current);
    setMessage(text);
    timer.current = setTimeout(() => setMessage(''), 5000);
  }, []);
  useEffect(() => () => clearTimeout(timer.current), []);
  return <Feedback.Provider value={notify}>
    {children}
    <div className="toast-region" role="status">{message && <div className="toast"><CircleCheck size={19} />{message}</div>}</div>
  </Feedback.Provider>;
}
