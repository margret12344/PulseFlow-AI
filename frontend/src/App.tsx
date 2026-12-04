import { lazy } from 'react';
import { Route, Routes } from 'react-router-dom';
import { Shell } from '@/components/Shell';
import { Login } from '@/features/auth/Login';
import { Protected, Unavailable } from './routes';

const Dashboard = lazy(() => import('@/features/dashboard/Dashboard').then(({ Dashboard }) => ({ default: Dashboard })));
const Tickets = lazy(() => import('@/features/tickets/Tickets').then(({ Tickets }) => ({ default: Tickets })));
const TicketDetail = lazy(() => import('@/features/tickets/TicketDetail').then(({ TicketDetail }) => ({ default: TicketDetail })));
const NewTicket = lazy(() => import('@/features/tickets/TicketForm').then(({ NewTicket }) => ({ default: NewTicket })));
const Users = lazy(() => import('@/features/admin/Users').then(({ Users }) => ({ default: Users })));
const NewUser = lazy(() => import('@/features/admin/Users').then(({ NewUser }) => ({ default: NewUser })));
const Directory = lazy(() => import('@/features/admin/Directory').then(({ Directory }) => ({ default: Directory })));
const ReviewQueue = lazy(() => import('@/features/reviews/ReviewQueue').then(({ ReviewQueue }) => ({ default: ReviewQueue })));

export function App() {
  return <Routes>
    <Route path="/login" element={<Login />} />
    <Route element={<Protected />}>
      <Route element={<Shell />}>
        <Route index element={<Dashboard />} />
        <Route path="tickets" element={<Tickets />} />
        <Route path="tickets/new" element={<NewTicket />} />
        <Route path="tickets/:id" element={<TicketDetail />} />
        <Route element={<Protected roles={['admin', 'support']} />}>
          <Route path="reviews" element={<ReviewQueue />} />
        </Route>
        <Route element={<Protected roles={['admin']} />}>
          <Route path="users" element={<Users />} />
          <Route path="users/new" element={<NewUser />} />
          <Route path="directory" element={<Directory />} />
        </Route>
        <Route path="*" element={<Unavailable />} />
      </Route>
    </Route>
  </Routes>;
}
