import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Check, LayoutGrid, MessageCircle, Store, Stethoscope, Truck } from 'lucide-react';
import { ApiError, chooseTemplate, fetchTemplates } from '../api/client';
import type { Template } from '../api/types';
import { useSession } from '../session';
import { Button, Card, InlineError, Spinner } from '../components/ui';

const templateIcons: Record<string, typeof Store> = {
  kiriana: Store,
  clinic: Stethoscope,
  boutique: Truck,
  services: LayoutGrid
};

export function OnboardingTemplate() {
  const navigate = useNavigate();
  const { refresh } = useSession();
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [provisioning, setProvisioning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchTemplates()
      .then((result) => {
        if (active) {
          setTemplates(result);
        }
      })
      .catch((cause) => {
        if (active) {
          setLoadError(cause instanceof ApiError ? cause.message : 'Could not load templates.');
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const pick = async (template: Template) => {
    setSelected(template.key);
    setProvisioning(true);
    setError(null);
    try {
      await chooseTemplate(template.key);
      await refresh();
      navigate('/app');
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not provision this template.');
      setProvisioning(false);
      setSelected(null);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
              K
            </span>
            <span className="text-[17px] font-semibold text-slate-900">Karobar OS</span>
          </div>
          <Link to="/onboarding/whatsapp" className="text-[13px] font-medium text-slate-500 hover:text-slate-800">
            Back to WhatsApp
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-14">
        <p className="text-[13px] font-semibold uppercase tracking-wide text-emerald-700">
          Step 2 of 2
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
          Pick the template that matches your trade
        </h1>
        <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-slate-600">
          Your choice decides the modules, the agent tools and the demo records that get built. The
          dashboard renders exactly what your template creates — nothing more.
        </p>

        {loading && (
          <div className="mt-10">
            <Spinner label="Loading templates" />
          </div>
        )}
        {loadError && (
          <div className="mt-8 max-w-lg">
            <InlineError message={loadError} />
          </div>
        )}

        <div className="mt-10 grid gap-5 lg:grid-cols-2">
          {templates.map((template) => {
            const Icon = templateIcons[template.key] ?? Store;
            const active = selected === template.key;
            return (
              <Card key={template.key} padded={false}>
                <div className="p-5">
                  <div className="flex items-start gap-3">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                      <Icon size={20} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <h2 className="text-[17px] font-semibold text-slate-900">{template.name}</h2>
                      <p className="mt-0.5 text-[13px] font-medium text-emerald-700">{template.tagline}</p>
                    </div>
                  </div>
                  <p className="mt-3 text-[14px] leading-relaxed text-slate-600">{template.description}</p>

                  {template.tracks.length > 0 && (
                    <div className="mt-4 flex flex-wrap gap-1.5">
                      {template.tracks.map((track) => (
                        <span
                          key={track}
                          className="rounded-md bg-slate-100 px-2 py-0.5 text-[12px] font-medium text-slate-600"
                        >
                          {track}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="mt-4">
                    <p className="text-[12px] font-semibold uppercase tracking-wide text-slate-500">
                      Modules created
                    </p>
                    <ul className="mt-2 space-y-1">
                      {template.modules.map((module) => (
                        <li key={module.key} className="flex items-center gap-2 text-[13px] text-slate-700">
                          <Check size={13} className="shrink-0 text-emerald-600" />
                          {module.title}
                          <span className="text-slate-400">({module.fields.length} fields)</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {template.sample_messages.length > 0 && (
                    <div className="mt-4">
                      <p className="text-[12px] font-semibold uppercase tracking-wide text-slate-500">
                        Customers can send
                      </p>
                      <ul className="mt-2 space-y-1.5">
                        {template.sample_messages.map((message) => (
                          <li
                            key={message}
                            className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-[13px] text-slate-700"
                          >
                            <MessageCircle size={13} className="mt-0.5 shrink-0 text-slate-400" />
                            {message}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between gap-3 border-t border-slate-200 px-5 py-3">
                  <span className="text-[12px] text-slate-500">
                    {template.tools.length} agent tools enabled
                  </span>
                  <Button
                    size="sm"
                    loading={provisioning && active}
                    onClick={() => void pick(template)}
                  >
                    Use this template
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>

        {error && (
          <div className="mt-6 max-w-lg">
            <InlineError message={error} />
          </div>
        )}
      </main>
    </div>
  );
}
