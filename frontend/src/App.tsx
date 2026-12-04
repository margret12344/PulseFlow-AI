import { Route, Routes } from 'react-router-dom';
import { Shell } from '@/components/Shell';
import { Login } from '@/features/auth/Login';
import { Dashboard } from '@/features/dashboard/Dashboard';
import { TicketDetail } from '@/features/tickets/TicketDetail';
import { NewTicket } from '@/features/tickets/TicketForm';
import { Tickets } from '@/features/tickets/Tickets';
import { Protected, Unavailable } from './routes';

export function App() {
  return <Routes>
    <Route path="/login" element={<Login />} />
    <Route element={<Protected />}>
      <Route element={<Shell />}>
        <Route index element={<Dashboard />} />
        <Route path="tickets" element={<Tickets />} />
        <Route path="tickets/new" element={<NewTicket />} />
        <Route path="tickets/:id" element={<TicketDetail />} />
        <Route path="*" element={<Unavailable />} />
      </Route>
    </Route>
  </Routes>;
}
