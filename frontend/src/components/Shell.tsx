import { Activity, Building2, ChevronDown, ChevronRight, ClipboardList, LayoutDashboard, LogOut, Menu, Plus, ShieldCheck, Users, X } from 'lucide-react';
import { Suspense, useEffect, useRef } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import type { Role } from '@/api/types';
import { useAuth } from '@/features/auth/session';
import { initials, roleName } from '@/lib/utils';
import { Loading } from './common';
import { Button } from './ui/button';

const nav = [
  { label: 'Overview', path: '/', icon: LayoutDashboard, group: 'Workspace' },
  { label: 'Tickets', path: '/tickets', icon: ClipboardList, group: 'Workspace' },
  { label: 'AI review', path: '/reviews', icon: ShieldCheck, group: 'Workspace', roles: ['admin', 'support'] },
  { label: 'Users', path: '/users', icon: Users, group: 'Administration', roles: ['admin'] },
  { label: 'Reference data', path: '/directory', icon: Building2, group: 'Administration', roles: ['admin'] },
];
export const navigationFor = (role: Role) => nav.filter((entry) => !entry.roles || entry.roles.includes(role));

function Navigation({ role, close }: { role: Role; close?: () => void }) {
  const entries = navigationFor(role);
  return <><Link className="brand-lockup sidebar-brand" to="/" onClick={close}><span className="brand-symbol"><Activity size={24} /></span><span>PulseFlow <b>AI</b><small>HOSPITAL IT SERVICE DESK</small></span></Link>
    <nav aria-label="Main navigation" className="sidebar-nav">
      {['Workspace', 'Administration'].map((group) => {
        const groupEntries = entries.filter((entry) => entry.group === group);
        return groupEntries.length > 0 && <div className="nav-group" key={group}>
          <p>{group}</p>{groupEntries.map(({ label, path, icon: Icon }) => <NavLink to={path} end={path === '/'} key={path} onClick={close}><Icon size={19} /> <span>{label}</span><ChevronRight className="nav-chevron" size={15} /></NavLink>)}
        </div>;
      })}
    </nav>
    <div className="sidebar-footer"><span className="sidebar-footer-icon"><ShieldCheck size={18} /></span><span><strong>Hospital service desk</strong><small>{roleName[role]} workspace</small></span></div>
  </>;
}

export function Shell() {
  const { session, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const dialog = useRef<HTMLDialogElement>(null);
  const profile = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    dialog.current?.close();
    if (profile.current) profile.current.open = false;
    if (!location.hash) window.scrollTo(0, 0);
  }, [location.pathname, location.hash]);
  useEffect(() => {
    const desktop = window.matchMedia('(min-width: 761px)');
    const close = (event: MediaQueryListEvent) => { if (event.matches) dialog.current?.close(); };
    desktop.addEventListener('change', close);
    return () => desktop.removeEventListener('change', close);
  }, []);
  if (!session) return null;
  const { role, user } = session;
  const active = navigationFor(role).find((entry) => entry.path !== '/' && location.pathname.startsWith(entry.path));
  return <div className="shell">
    <a href="#main-content" className="skip-link">Skip to content</a>
    <aside className="sidebar desktop-sidebar"><Navigation role={role} /></aside>
    <dialog ref={dialog} className="mobile-drawer" aria-label="Workspace navigation" onClick={(event) => { if (event.target === event.currentTarget) dialog.current?.close(); }}>
      <div className="sidebar drawer-sidebar"><Button variant="ghost" size="icon" className="drawer-close" onClick={() => dialog.current?.close()} aria-label="Close menu"><X size={20} /></Button><Navigation role={role} close={() => dialog.current?.close()} /></div>
    </dialog>
    <div className="shell-body">
      <header className="topbar">
        <div className="topbar-start">
          <Button variant="ghost" size="icon" className="mobile-menu" onClick={() => dialog.current?.showModal()} aria-label="Open menu"><Menu size={22} /></Button>
          <nav aria-label="Breadcrumb" className="breadcrumb"><Link to="/">Workspace</Link><ChevronRight size={14} /><span aria-current="page">{active?.label ?? 'Overview'}</span></nav>
        </div>
        <div className="topbar-end">
          <Button asChild size="sm" className="top-create"><Link to="/tickets/new"><Plus size={16} /> <span>New ticket</span></Link></Button>
          <div className="top-divider" />
          <details ref={profile} className="profile" onKeyDown={(event) => { if (event.key === 'Escape' && profile.current?.open) { profile.current.open = false; profile.current.querySelector('summary')?.focus(); } }}>
            <summary aria-label="Account menu"><span className="avatar" aria-hidden="true">{initials(user.full_name)}</span><span className="profile-name"><strong>{user.full_name}</strong><span>{roleName[role]}</span></span><ChevronDown size={15} /></summary>
            <div className="profile-panel"><strong>{user.full_name}</strong><p>{user.email}</p><Button variant="ghost" size="sm" onClick={() => { signOut(); void navigate('/login', { replace: true }); }}><LogOut size={16} /> Sign out</Button></div>
          </details>
        </div>
      </header>
      <main id="main-content" tabIndex={-1} className="content"><Suspense fallback={<Loading label="Loading workspace…" />}><Outlet /></Suspense></main>
    </div>
  </div>;
}
