import type { ReactNode } from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import type { Role } from '@/api/types';
import { Empty, PageHeading } from '@/components/common';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/features/auth/session';
import { Link } from 'react-router-dom';

export function Protected({ roles, children }: { roles?: Role[]; children?: ReactNode }) {
  const { session } = useAuth();
  const { pathname, search } = useLocation();
  if (!session) return <Navigate replace to="/login" state={{ from: pathname + search }} />;
  if (roles && !roles.includes(session.role)) return <Unavailable title="Access restricted" description="Your role does not have access to this page." />;
  return children ?? <Outlet />;
}

export function Unavailable({ title = 'Page not found', description = 'This page is not available. Check the address or return to your overview.' }: { title?: string; description?: string }) {
  return <><PageHeading section="Workspace" title={title} /><div className="surface"><Empty title={description} action={<Button asChild><Link to="/">Go to overview</Link></Button>} /></div></>;
}
