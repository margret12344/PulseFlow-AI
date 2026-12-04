import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { UserPlus } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { api } from '@/api/endpoints';
import { pageParams, useDepartments } from '@/api/queries';
import type { User } from '@/api/types';
import { Badge, Empty, ErrorNotice, Field, Loading, PageHeading, Pagination, Refresh, Section, useFeedback } from '@/components/common';
import { Confirm } from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/features/auth/session';
import { optionalId } from '@/features/tickets/rules';
import { initials, lookup } from '@/lib/utils';

export function Users() {
  const [page, setPage] = useState(0);
  const size = 20;
  const { session } = useAuth();
  const departments = useDepartments();
  const query = useQuery({ queryKey: ['users', page], queryFn: ({ signal }) => api.users(pageParams(page, size), signal) });
  const cache = useQueryClient();
  const notify = useFeedback();
  const update = useMutation({ mutationFn: (user: User) => api.changeActive(user.id, !user.is_active), onSuccess: (user) => {
    void cache.invalidateQueries({ queryKey: ['users'] });
    notify(user.is_active ? 'Account activated.' : 'Account deactivated.');
  } });
  const users = query.data?.slice(0, size) ?? [];

  return <>
    <PageHeading section="Administration" title="Users" description="Provision service desk accounts and manage access." action={<Button asChild><Link to="/users/new"><UserPlus size={17} /> Create user</Link></Button>} />
    <Section title="User directory" description="Newest accounts first" action={<Refresh onClick={() => void query.refetch()} busy={query.isFetching} />}>
      {(update.error || departments.error) && <div className="section-body stack"><ErrorNotice error={update.error} /><ErrorNotice error={departments.error} retry={() => void departments.refetch()} /></div>}
      {query.isPending ? <Loading label="Loading users…" /> : query.isError ? <div className="section-body"><ErrorNotice error={query.error} retry={() => void query.refetch()} /></div>
        : users.length ? <div className="table-scroll" tabIndex={0} role="region" aria-label="User directory results">
          <table className="data-table" aria-label="Users"><thead><tr><th scope="col">Name and email</th><th scope="col">Department</th><th scope="col">Account status</th><th scope="col">Action</th></tr></thead>
            <tbody>{users.map((user) => <tr key={user.id}>
              <td><div className="flex min-w-44 items-center gap-2.5"><span className="avatar" aria-hidden="true">{initials(user.full_name)}</span><div className="min-w-0 break-all"><strong dir="auto">{user.full_name}</strong><p className="subtle" dir="ltr">{user.email}</p></div></div></td>
              <td>{lookup(departments.data, user.department_id, 'Not assigned')}</td><td><Badge value={user.is_active ? 'Active' : 'Inactive'} /></td>
              <td>{session?.user.id === user.id ? <span className="subtle whitespace-nowrap">Your account</span> : user.is_active ? <Confirm
                trigger={<Button size="sm" variant="outline" disabled={update.isPending} aria-label={`Deactivate ${user.full_name}`}>Deactivate</Button>}
                title="Deactivate this account?" description={`${user.full_name} will lose access to the service desk until their account is activated again.`}
                action="Deactivate" destructive onConfirm={() => update.mutate(user)} />
                : <Button size="sm" variant="outline" disabled={update.isPending} aria-label={`Activate ${user.full_name}`} onClick={() => update.mutate(user)}>Activate</Button>}</td>
            </tr>)}</tbody>
          </table>
        </div> : <Empty title="No user accounts on this page" />}
      {!query.isPending && !query.isError && <Pagination page={page} size={size} count={users.length} busy={query.isFetching} hasNext={(query.data?.length ?? 0) > size} onChange={setPage} />}
    </Section>
    <p className="subtle mt-3">Administrators cannot be deactivated. The API does not expose other users’ roles in this directory.</p>
  </>;
}

const userSchema = z.object({
  full_name: z.string().trim().min(1, 'Enter the user’s full name.').max(150, 'Use 150 characters or fewer.'),
  email: z.string().trim().max(255, 'Use 255 characters or fewer.').regex(/^[^\s@]+@[^\s@]+$/, 'Enter a valid email address.'),
  password: z.string().min(12, 'Use at least 12 characters.').max(128, 'Use 128 characters or fewer.'),
  role: z.enum(['requester', 'support']),
  department_id: optionalId,
});

export function NewUser() {
  const departments = useDepartments();
  const cache = useQueryClient();
  const navigate = useNavigate();
  const notify = useFeedback();
  const form = useForm<z.input<typeof userSchema>>({ resolver: zodResolver(userSchema), defaultValues: { full_name: '', email: '', password: '', role: 'requester', department_id: '' } });
  const { errors, isSubmitting } = form.formState;
  const [error, setError] = useState<unknown>(null);

  return <>
    <PageHeading back={{ to: '/users', label: 'Back to users' }} title="Create user" description="Set up a Requester or IT Support account." />
    <Section title="Account details" className="form-panel" description="Accounts are active as soon as they are created.">
      <div className="section-body"><form noValidate className="form-grid" onSubmit={form.handleSubmit(async ({ department_id, ...values }) => {
        setError(null);
        form.resetField('password');
        try {
          // Keep credential-bearing input out of the durable mutation cache.
          await api.createUser({ ...values, department_id: department_id || null });
          void cache.invalidateQueries({ queryKey: ['users'] });
          notify('User account created.');
          void navigate('/users');
        } catch (failure) { setError(failure); }
      })}>
        <div className="form-columns">
          <Field id="user-name" label="Full name" error={errors.full_name?.message}><input id="user-name" maxLength={150} autoComplete="off" aria-invalid={!!errors.full_name} aria-describedby={errors.full_name && 'user-name-help'} {...form.register('full_name')} /></Field>
          <Field id="user-email" label="Email address" error={errors.email?.message}><input id="user-email" type="email" maxLength={255} autoComplete="off" aria-invalid={!!errors.email} aria-describedby={errors.email && 'user-email-help'} {...form.register('email')} /></Field>
        </div>
        <div className="form-columns">
          <Field id="user-role" label="Role" error={errors.role?.message}><select id="user-role" aria-invalid={!!errors.role} aria-describedby={errors.role && 'user-role-help'} {...form.register('role')}><option value="requester">Requester</option><option value="support">IT Support</option></select></Field>
          <Field id="user-department" label="Department (optional)" error={errors.department_id?.message} hint="Support users can only see tickets assigned to their department.">
            <select id="user-department" aria-describedby="user-department-help" aria-invalid={!!errors.department_id} disabled={departments.isPending || departments.isError} {...form.register('department_id')}>
              <option value="">{departments.isPending ? 'Loading departments…' : 'No department'}</option>{departments.data?.map(({ id, name }) => <option value={id} key={id}>{name}</option>)}
            </select>
          </Field>
        </div>
        <Field id="user-password" label="Initial password" hint="Use 12–128 characters. Share it with the account holder through an approved secure channel." error={errors.password?.message}>
          <input id="user-password" type="password" autoComplete="new-password" maxLength={128} aria-invalid={!!errors.password} aria-describedby="user-password-help" {...form.register('password')} />
        </Field>
        <ErrorNotice error={departments.error} retry={() => void departments.refetch()} />
        <ErrorNotice error={error} />
        <div className="form-actions"><Button asChild variant="outline"><Link to="/users">Cancel</Link></Button><Button type="submit" disabled={isSubmitting}><UserPlus size={16} />{isSubmitting ? 'Creating…' : 'Create user'}</Button></div>
      </form></div>
    </Section>
  </>;
}
