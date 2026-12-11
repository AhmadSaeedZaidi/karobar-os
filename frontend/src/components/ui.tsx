import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from 'react';
import { Loader2 } from 'lucide-react';

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'success';
type ButtonSize = 'sm' | 'md';

const buttonVariants: Record<ButtonVariant, string> = {
  primary: 'bg-emerald-600 text-white hover:bg-emerald-700 disabled:bg-emerald-300',
  secondary: 'bg-white text-slate-700 border border-slate-300 hover:bg-slate-50 disabled:text-slate-400',
  ghost: 'bg-transparent text-slate-600 hover:bg-slate-100 disabled:text-slate-400',
  danger: 'bg-red-600 text-white hover:bg-red-700 disabled:bg-red-300',
  success: 'bg-emerald-600 text-white hover:bg-emerald-700 disabled:bg-emerald-300'
};

const buttonSizes: Record<ButtonSize, string> = {
  sm: 'h-8 px-3 text-[13px]',
  md: 'h-10 px-4 text-sm'
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: ReactNode;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  className = '',
  children,
  disabled,
  ...rest
}: ButtonProps) {
  return (
    <button
      type="button"
      disabled={disabled || loading}
      className={
        'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:cursor-not-allowed ' +
        buttonVariants[variant] +
        ' ' +
        buttonSizes[size] +
        ' ' +
        className
      }
      {...rest}
    >
      {loading ? <Loader2 size={15} className="animate-spin" /> : icon}
      {children}
    </button>
  );
}

export interface CardProps {
  title?: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  padded?: boolean;
}

export function Card({ title, subtitle, actions, children, className = '', padded = true }: CardProps) {
  return (
    <section
      className={'rounded-xl border border-slate-200 bg-white shadow-panel ' + className}
    >
      {(title || actions) && (
        <header className="flex items-start justify-between gap-4 border-b border-slate-200 px-4 py-3">
          <div className="min-w-0">
            {title && <h2 className="text-[15px] font-semibold text-slate-900">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-[13px] text-slate-500">{subtitle}</p>}
          </div>
          {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className={padded ? 'p-4' : ''}>{children}</div>
    </section>
  );
}

export type BadgeTone = 'neutral' | 'emerald' | 'amber' | 'red' | 'sky' | 'violet';

const badgeTones: Record<BadgeTone, string> = {
  neutral: 'bg-slate-100 text-slate-700 ring-slate-200',
  emerald: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  amber: 'bg-amber-50 text-amber-900 ring-amber-200',
  red: 'bg-red-50 text-red-800 ring-red-200',
  sky: 'bg-sky-50 text-sky-800 ring-sky-200',
  violet: 'bg-violet-50 text-violet-800 ring-violet-200'
};

export function Badge({
  tone = 'neutral',
  children,
  className = ''
}: {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={
        'inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[12px] font-medium ring-1 ring-inset ' +
        badgeTones[tone] +
        ' ' +
        className
      }
    >
      {children}
    </span>
  );
}

export function statusTone(status: string): BadgeTone {
  const value = status.toLowerCase();
  if (value.includes('pending') || value.includes('await') || value.includes('review')) {
    return 'amber';
  }
  if (value.includes('approv') || value.includes('paid') || value.includes('done') || value.includes('completed')) {
    return 'emerald';
  }
  if (value.includes('reject') || value.includes('cancel') || value.includes('fail') || value.includes('out_of_stock')) {
    return 'red';
  }
  if (value.includes('handover') || value.includes('open')) {
    return 'sky';
  }
  return 'neutral';
}

export function Spinner({ label }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-slate-500">
      <Loader2 size={15} className="animate-spin" />
      {label && <span className="text-[13px]">{label}</span>}
    </span>
  );
}

export function EmptyState({
  title,
  hint,
  icon,
  action
}: {
  title: string;
  hint?: string;
  icon?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 px-6 py-12 text-center">
      {icon && <div className="text-slate-300">{icon}</div>}
      <div>
        <p className="text-sm font-medium text-slate-700">{title}</p>
        {hint && <p className="mt-1 max-w-sm text-[13px] text-slate-500">{hint}</p>}
      </div>
      {action}
    </div>
  );
}

export interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string;
}

export function Field({ label, hint, error, className = '', ...rest }: FieldProps) {
  return (
    <label className={'block ' + className}>
      <span className="block text-[13px] font-medium text-slate-700">{label}</span>
      <input
        className={
          'mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600 ' +
          (error ? 'border-red-400' : '')
        }
        {...rest}
      />
      {hint && !error && <span className="mt-1 block text-[12px] text-slate-500">{hint}</span>}
      {error && <span className="mt-1 block text-[12px] font-medium text-red-700">{error}</span>}
    </label>
  );
}

export function InlineError({ message }: { message: string | null }) {
  if (!message) {
    return null;
  }
  return (
    <div
      role="alert"
      className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-[13px] font-medium text-red-800"
    >
      {message}
    </div>
  );
}
