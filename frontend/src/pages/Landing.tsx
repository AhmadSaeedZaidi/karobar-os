import { Link } from 'react-router-dom';
import { ArrowRight, MessageSquare, LayoutDashboard, Sparkles, ShieldCheck, Check } from 'lucide-react';
import { URDU } from '../lib/roman-urdu';

const steps = [
  {
    title: 'Attach your WhatsApp number',
    body: 'Point Karobar OS at the WhatsApp Business number your customers already message. No migration, no new app for your team.',
    urdu: URDU.stepAttach,
    icon: MessageSquare
  },
  {
    title: 'Choose your business template',
    body: 'Kiriana, clinic, boutique or services. Your pick decides which modules, agent tools and demo records the system builds.',
    urdu: URDU.stepTemplate,
    icon: LayoutDashboard
  },
  {
    title: 'Automation goes live',
    body: 'An AI agent answers on WhatsApp, writes to your records, and asks you before anything risky. You watch it work in the dashboard.',
    urdu: URDU.stepLive,
    icon: Sparkles
  }
];

const pillars = [
  {
    title: 'The dashboard builds itself',
    body: 'Modules come from your template and render from the same configuration the agent uses. No per-template code, no stale screens.',
    icon: LayoutDashboard
  },
  {
    title: 'A person approves the risky parts',
    body: 'Large stock writes, sending to a new number, spending money: those queue as approvals and wait for you.',
    icon: ShieldCheck
  },
  {
    title: 'Built for the way you trade',
    body: 'Urdu, Roman Urdu or English. The agent replies in the language the customer wrote in, and never invents a price or a stock count.',
    icon: MessageSquare
  }
];

export function Landing() {
  return (
    <div className="min-h-screen bg-white">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
              K
            </span>
            <span className="text-[17px] font-semibold tracking-tight text-slate-900">Karobar OS</span>
          </div>
          <nav className="flex items-center gap-2">
            <Link
              to="/login"
              className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              Log in
            </Link>
            <Link
              to="/signup"
              className="inline-flex h-9 items-center rounded-lg bg-emerald-600 px-4 text-sm font-medium text-white hover:bg-emerald-700"
            >
              Start free
            </Link>
          </nav>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-6 pb-16 pt-20">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-[13px] font-medium text-emerald-800 ring-1 ring-inset ring-emerald-200">
            WhatsApp back office for small businesses
          </span>
          <h1 className="mt-6 text-5xl font-bold leading-[1.08] tracking-tight text-slate-900 sm:text-6xl">
            Your WhatsApp number, run as a business.
          </h1>
          <p className="mt-6 max-w-2xl text-[19px] leading-relaxed text-slate-600">
            Karobar OS turns a WhatsApp Business number into a working back office. Attach the number,
            choose the template that matches your trade, and the system builds your agent, its tools,
            your dashboard and your records — then keeps them running while you sell.
          </p>
          <p className="mt-4 max-w-2xl text-[16px] font-medium leading-relaxed text-emerald-700">
            {URDU.heroLine}
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-3">
            <Link
              to="/signup"
              className="inline-flex h-12 items-center gap-2 rounded-xl bg-emerald-600 px-6 text-[15px] font-semibold text-white hover:bg-emerald-700"
            >
              Start free
              <ArrowRight size={18} />
            </Link>
            <Link
              to="/login"
              className="inline-flex h-12 items-center rounded-xl border border-slate-300 bg-white px-6 text-[15px] font-semibold text-slate-700 hover:bg-slate-50"
            >
              Log in
            </Link>
          </div>
          <p className="mt-4 text-[13px] text-slate-500">
            No card needed. Every demo record is made up and labelled as such.
          </p>
        </div>
      </section>

      <section className="border-y border-slate-200 bg-slate-50">
        <div className="mx-auto max-w-6xl px-6 py-16">
          <h2 className="text-3xl font-bold tracking-tight text-slate-900">
            Three steps and you are live
          </h2>
          <p className="mt-3 max-w-2xl text-[15px] text-slate-600">
            The whole setup happens in one sitting. You do not need a developer, a consultant or a
            new phone.
          </p>
          <ol className="mt-10 grid gap-5 md:grid-cols-3">
            {steps.map((step, index) => (
              <li key={step.title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-panel">
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
                    {index + 1}
                  </span>
                  <step.icon size={20} className="text-slate-400" />
                </div>
                <h3 className="mt-4 text-[18px] font-semibold text-slate-900">{step.title}</h3>
                <p className="mt-2 text-[15px] leading-relaxed text-slate-600">{step.body}</p>
                <p className="mt-2 text-[14px] font-medium text-emerald-700">{step.urdu}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-3xl font-bold tracking-tight text-slate-900">
          What you get once it is running
        </h2>
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {pillars.map((pillar) => (
            <div key={pillar.title} className="rounded-xl border border-slate-200 bg-white p-6">
              <pillar.icon size={22} className="text-emerald-600" />
              <h3 className="mt-4 text-[18px] font-semibold text-slate-900">{pillar.title}</h3>
              <p className="mt-2 text-[15px] leading-relaxed text-slate-600">{pillar.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-t border-slate-200 bg-slate-900">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-6 px-6 py-14">
          <div>
            <h2 className="text-2xl font-bold text-white">Ready to put your number to work?</h2>
            <p className="mt-2 text-[15px] text-slate-300">
              Sign up, attach WhatsApp, pick a template. The agent is live in minutes.
            </p>
          </div>
          <Link
            to="/signup"
            className="inline-flex h-12 items-center gap-2 rounded-xl bg-emerald-500 px-6 text-[15px] font-semibold text-white hover:bg-emerald-400"
          >
            Start free
            <ArrowRight size={18} />
          </Link>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-8 text-[13px] text-slate-500">
          <span className="font-medium text-slate-700">Karobar OS</span>
          <span className="inline-flex items-center gap-1.5">
            <Check size={14} className="text-emerald-600" />
            All demo data is made up and clearly labelled.
          </span>
        </div>
      </footer>
    </div>
  );
}
