import { zodResolver } from '@hookform/resolvers/zod';
import { Activity, ArrowRight, ClipboardList, Eye, EyeOff, ShieldCheck, Stethoscope } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Navigate, useLocation } from 'react-router-dom';
import { z } from 'zod';
import { ErrorNotice, Field } from '@/components/common';
import { Button } from '@/components/ui/button';
import { useAuth } from './session';

const schema = z.object({
  email: z.string().trim().min(1, 'Enter your email address.').max(255, 'Use 255 characters or fewer.')
    .regex(/^[^\s@]+@[^\s@]+$/, 'Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
});

export function Login() {
  const auth = useAuth();
  const location = useLocation();
  const [visible, setVisible] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const { register, handleSubmit, resetField, formState: { errors, isSubmitting } } = useForm({ resolver: zodResolver(schema), defaultValues: { email: '', password: '' } });

  if (auth.session) {
    const next: unknown = location.state?.from;
    const safe = typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') && !next.includes('\\') && !next.startsWith('/login');
    return <Navigate replace to={safe ? next : '/'} />;
  }

  return <main className="login-layout">
    <aside className="login-brand">
      <div className="brand-lockup"><span className="brand-symbol"><Activity /></span><span>PulseFlow <b>AI</b><small>HOSPITAL IT SERVICE DESK</small></span></div>
      <div className="login-story">
        <p className="login-kicker"><span /> HOSPITAL OPERATIONS</p>
        <h2>Better IT support.<br /><em>Better care.</em></h2>
        <p>A shared workspace to report issues, coordinate technical support, and keep your hospital running.</p>
        <div className="login-capabilities">
          <span><ClipboardList size={17} /> Ticket management</span>
          <span><Stethoscope size={17} /> Built for hospital teams</span>
        </div>
      </div>
      <div className="login-brand-footer"><ShieldCheck size={16} /> Authorized personnel only</div>
      <svg className="login-art" viewBox="0 0 600 330" aria-hidden="true">
        <path d="M0 210H128l28-40 31 85 48-151 45 110 24-40 18 36h278" fill="none" stroke="currentColor" strokeWidth="2" />
        <circle cx="235" cy="104" r="7" fill="currentColor" />
      </svg>
    </aside>
    <div className="login-main">
      <div className="login-form-wrap">
        <div className="mobile-brand brand-lockup"><span className="brand-symbol"><Activity /></span><span>PulseFlow <b>AI</b></span></div>
        <span className="login-form-icon"><ShieldCheck size={25} /></span>
        <p className="eyebrow">HOSPITAL SERVICE DESK</p>
        <h1>Sign in to PulseFlow AI</h1>
        <p className="page-description">Use your hospital IT account to access your workspace.</p>
        {auth.expired && <p className="inline-info" role="status">Your session ended. Sign in to continue.</p>}
        <form noValidate className="login-form" onSubmit={handleSubmit(async ({ email, password }) => {
          setError(null);
          resetField('password');
          setVisible(false);
          try { await auth.signIn(email, password); } catch (failure) { setError(failure); }
        })}>
          <Field id="login-email" label="Email address" error={errors.email?.message}>
            <input id="login-email" type="email" autoComplete="username" placeholder="name@hospital.org" aria-invalid={!!errors.email} aria-describedby={errors.email && 'login-email-help'} {...register('email')} />
          </Field>
          <Field id="login-password" label="Password" error={errors.password?.message}>
            <div className="password-input"><input id="login-password" type={visible ? 'text' : 'password'} autoComplete="current-password" placeholder="Enter your password" aria-invalid={!!errors.password} aria-describedby={errors.password && 'login-password-help'} {...register('password')} />
              <button type="button" aria-label={visible ? 'Hide password' : 'Show password'} aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={18} /> : <Eye size={18} />}</button>
            </div>
          </Field>
          <ErrorNotice error={error} />
          <Button className="login-submit" type="submit" disabled={isSubmitting}>{isSubmitting ? 'Signing in…' : 'Sign in'} <ArrowRight size={17} /></Button>
        </form>
        <p className="login-help">Need access? Contact your hospital IT administrator.</p>
      </div>
    </div>
  </main>;
}
