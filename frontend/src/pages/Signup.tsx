import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError, signup } from '../api/client';
import { AuthShell } from '../components/AuthShell';
import { useSession } from '../session';
import { Button, Field, InlineError } from '../components/ui';

interface Errors {
  email?: string;
  password?: string;
  full_name?: string;
  business_name?: string;
  form?: string;
}

export function Signup() {
  const navigate = useNavigate();
  const { refresh } = useSession();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [businessName, setBusinessName] = useState('');
  const [errors, setErrors] = useState<Errors>({});
  const [submitting, setSubmitting] = useState(false);

  const validate = (): boolean => {
    const next: Errors = {};
    if (!fullName.trim()) {
      next.full_name = 'Tell us your name.';
    }
    if (!businessName.trim()) {
      next.business_name = 'Give your shop or practice a name.';
    }
    if (!email.trim()) {
      next.email = 'Email is required.';
    } else if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      next.email = 'That does not look like an email address.';
    }
    if (!password) {
      next.password = 'Password is required.';
    } else if (password.length < 8) {
      next.password = 'Use at least 8 characters.';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!validate()) {
      return;
    }
    setSubmitting(true);
    setErrors({});
    try {
      await signup({
        email: email.trim(),
        password,
        full_name: fullName.trim(),
        business_name: businessName.trim()
      });
      await refresh();
      navigate('/onboarding/whatsapp');
    } catch (cause) {
      setErrors({ form: cause instanceof ApiError ? cause.message : 'Sign up failed. Try again.' });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Create your workspace"
      subtitle="Start with your name and the name of your business. You will attach WhatsApp next."
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-emerald-700 hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        <InlineError message={errors.form ?? null} />
        <Field
          label="Your name"
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
          placeholder="Ahmad Saeed"
          autoComplete="name"
          error={errors.full_name}
        />
        <Field
          label="Business name"
          value={businessName}
          onChange={(event) => setBusinessName(event.target.value)}
          placeholder="Al-Noor Traders"
          error={errors.business_name}
        />
        <Field
          label="Email"
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          placeholder="you@example.com"
          autoComplete="email"
          error={errors.email}
        />
        <Field
          label="Password"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="At least 8 characters"
          autoComplete="new-password"
          error={errors.password}
        />
        <Button type="submit" loading={submitting} className="w-full">
          Create workspace
        </Button>
      </form>
    </AuthShell>
  );
}
