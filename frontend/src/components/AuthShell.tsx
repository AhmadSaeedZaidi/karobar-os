import type { ReactNode } from 'react';

export function AuthShell({
  title,
  subtitle,
  children,
  footer
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  return (
    <div className="flex min-h-screen bg-slate-50">
      <div className="hidden w-1/2 flex-col justify-between bg-slate-900 p-12 lg:flex">
        <div className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
            K
          </span>
          <span className="text-[17px] font-semibold text-white">Karobar OS</span>
        </div>
        <div className="max-w-md">
          <p className="text-3xl font-bold leading-snug text-white">
            The shop floor, the inbox and the ledger in one place.
          </p>
          <p className="mt-4 text-[15px] leading-relaxed text-slate-400">
            Your agent answers customers on WhatsApp and writes straight into your records. You keep
            the decisions that matter.
          </p>
        </div>
        <p className="text-[13px] text-slate-500">Demo data is made up and labelled as demo data.</p>
      </div>
      <div className="flex w-full items-center justify-center px-6 py-12 lg:w-1/2">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2 lg:hidden">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
              K
            </span>
            <span className="text-[17px] font-semibold text-slate-900">Karobar OS</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
          <p className="mt-2 text-[14px] text-slate-600">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <p className="mt-6 text-[13px] text-slate-500">{footer}</p>
        </div>
      </div>
    </div>
  );
}
