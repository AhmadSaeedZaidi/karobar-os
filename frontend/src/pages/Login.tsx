import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError, login } from '../api/client';
import { AuthShell } from '../components/AuthShell';
import { useSession, type SessionState } from '../session';
import { Button, Field, InlineError } from '../components/ui';

function destinationFor(session: SessionState | null): string {
  if (session === null) {
    return '/login';
  }
  if (session.channel === null) {
    return '/onboarding/whatsapp';
  }
  if (session.business.template_key === null) {
    return '/onboarding/template';
  }
  return '/app';
}

export function Login() {
  const navigate = useNavigate();
  const { refresh } = useSession();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [fieldError, setFieldError] = useState<{ email?: string; password?: string }>({});
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const next: { email?: string; password?: string } = {};
    if (!email.trim()) {
      next.email = 'Email is required.';
    }
    if (!password) {
      next.password = 'Password is required.';
    }
    setFieldError(next);
    if (Object.keys(next).length > 0) {
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await login({ email: email.trim(), password });
      const session = await refresh();
      navigate(destinationFor(session));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Log in failed. Try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Log in"
      subtitle="Welcome back. Your dashboard is where you left it."
      footer={
        <>
          New here?{' '}
          <Link to="/signup" className="font-medium text-emerald-700 hover:underline">
            Create a workspace
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <InlineError message={error} />
        <Field
          label="Email"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          placeholder="you@example.com"
          autoComplete="email"
          error={fieldError.email}
        />
        <Field
          label="Password"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="current-password"
          error={fieldError.password}
        />
        <Button type="submit" loading={submitting} className="w-full">
          Log in
        </Button>
      </form>
    </AuthShell>
  );
}
