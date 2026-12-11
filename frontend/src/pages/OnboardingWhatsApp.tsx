import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CheckCircle2, ChevronDown, ChevronUp, MessageSquare, Phone, ShieldCheck } from 'lucide-react';
import { ApiError, attachWhatsapp, fetchWhatsappOptions } from '../api/client';
import type { WhatsappOption } from '../api/types';
import { useSession } from '../session';
import { CopyButton } from '../components/CopyButton';
import { Button, Card, Field, InlineError, Spinner } from '../components/ui';

export function OnboardingWhatsApp() {
  const navigate = useNavigate();
  const { refresh } = useSession();
  const [mode, setMode] = useState<string>('');
  const [options, setOptions] = useState<WhatsappOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [manualOpen, setManualOpen] = useState(false);
  const [phoneNumber, setPhoneNumber] = useState('');
  const [phoneNumberId, setPhoneNumberId] = useState('');
  const [accessToken, setAccessToken] = useState('');
  const [manualError, setManualError] = useState<string | null>(null);
  const [attaching, setAttaching] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [webhook, setWebhook] = useState<{ url: string; verify_token: string } | null>(null);

  useEffect(() => {
    let active = true;
    fetchWhatsappOptions()
      .then((result) => {
        if (!active) {
          return;
        }
        setMode(result.mode);
        setOptions(result.options);
      })
      .catch((cause) => {
        if (!active) {
          return;
        }
        setLoadError(cause instanceof ApiError ? cause.message : 'Could not load WhatsApp options.');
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

  const attach = async (payload: {
    phone_number: string;
    phone_number_id: string;
    access_token?: string;
  }) => {
    setAttaching(payload.phone_number_id);
    setError(null);
    setManualError(null);
    try {
      const result = await attachWhatsapp(payload);
      await refresh();
      setWebhook(result.webhook);
    } catch (cause) {
      const message = cause instanceof ApiError ? cause.message : 'Could not attach this number.';
      if (payload.access_token) {
        setManualError(message);
      } else {
        setError(message);
      }
    } finally {
      setAttaching(null);
    }
  };

  const submitManual = (event: React.FormEvent) => {
    event.preventDefault();
    if (!phoneNumber.trim() || !phoneNumberId.trim()) {
      setManualError('Phone number and phone number id are both required.');
      return;
    }
    void attach({
      phone_number: phoneNumber.trim(),
      phone_number_id: phoneNumberId.trim(),
      access_token: accessToken.trim() || undefined
    });
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between px-6">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-[15px] font-bold text-white">
              K
            </span>
            <span className="text-[17px] font-semibold text-slate-900">Karobar OS</span>
          </div>
          <Link
            to="/onboarding/template"
            className="text-[13px] font-medium text-slate-500 hover:text-slate-800"
          >
            Skip for now
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-6 py-14">
        <p className="text-[13px] font-semibold uppercase tracking-wide text-emerald-700">
          Step 1 of 2
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">
          Attach your WhatsApp number
        </h1>
        <p className="mt-3 max-w-xl text-[15px] leading-relaxed text-slate-600">
          Karobar OS talks to your number through the WhatsApp Cloud API. Pick the pre-authenticated
          demo number below, or connect your own number with its phone number id and access token.
        </p>

        <div className="mt-8 space-y-4">
          <Card
            title="Ready numbers"
            subtitle={
              mode
                ? 'Mode: ' + mode
                : 'These numbers are already authenticated for the demo.'
            }
          >
            {loading && <Spinner label="Loading numbers" />}
            {loadError && <InlineError message={loadError} />}
            {!loading && !loadError && options.length === 0 && (
              <p className="text-[13px] text-slate-500">
                No pre-authenticated numbers are available. Connect your own below.
              </p>
            )}
            <ul className="space-y-3">
              {options.map((option) => (
                <li
                  key={option.phone_number_id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 px-4 py-3"
                >
                  <div className="min-w-0">
                    <p className="flex items-center gap-2 text-sm font-medium text-slate-900">
                      <Phone size={15} className="text-emerald-600" />
                      {option.phone_number}
                    </p>
                    <p className="mt-0.5 truncate text-[12px] text-slate-500">
                      {option.label} · id {option.phone_number_id}
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="secondary"
                    loading={attaching === option.phone_number_id}
                    onClick={() =>
                      void attach({
                        phone_number: option.phone_number,
                        phone_number_id: option.phone_number_id
                      })
                    }
                  >
                    Attach this number
                  </Button>
                </li>
              ))}
            </ul>
            <InlineError message={error} />
          </Card>

          <Card padded={false}>
            <button
              type="button"
              onClick={() => setManualOpen((open) => !open)}
              className="flex w-full items-center justify-between px-4 py-3 text-left"
            >
              <span className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <ShieldCheck size={16} className="text-slate-400" />
                Connect your own number
              </span>
              {manualOpen ? (
                <ChevronUp size={16} className="text-slate-400" />
              ) : (
                <ChevronDown size={16} className="text-slate-400" />
              )}
            </button>
            {manualOpen && (
              <form onSubmit={submitManual} className="space-y-4 border-t border-slate-200 p-4" noValidate>
                <Field
                  label="Phone number"
                  value={phoneNumber}
                  onChange={(event) => setPhoneNumber(event.target.value)}
                  placeholder="+92 300 1234567"
                />
                <Field
                  label="Phone number id"
                  value={phoneNumberId}
                  onChange={(event) => setPhoneNumberId(event.target.value)}
                  placeholder="123456789012345"
                />
                <Field
                  label="Access token"
                  value={accessToken}
                  onChange={(event) => setAccessToken(event.target.value)}
                  placeholder="Permanent access token"
                  hint="Optional for the demo number. Required when connecting a number you own."
                />
                <InlineError message={manualError} />
                <Button type="submit" loading={attaching !== null}>
                  Attach number
                </Button>
              </form>
            )}
          </Card>
        </div>

        {webhook && (
          <Card
            className="mt-6 border-emerald-200 bg-emerald-50"
            title="Finish in the Meta dashboard"
            subtitle="Paste these two values into your WhatsApp app settings so the webhook is verified."
          >
            <div className="space-y-3">
              <div className="rounded-lg border border-emerald-200 bg-white p-3">
                <p className="text-[13px] font-medium text-slate-700">Callback URL</p>
                <div className="mt-1.5 flex items-center gap-2">
                  <code className="min-w-0 flex-1 break-all text-[13px] text-slate-900">{webhook.url}</code>
                  <CopyButton value={webhook.url} />
                </div>
              </div>
              <div className="rounded-lg border border-emerald-200 bg-white p-3">
                <p className="text-[13px] font-medium text-slate-700">Verify token</p>
                <div className="mt-1.5 flex items-center gap-2">
                  <code className="min-w-0 flex-1 break-all text-[13px] text-slate-900">
                    {webhook.verify_token}
                  </code>
                  <CopyButton value={webhook.verify_token} />
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <p className="flex items-center gap-2 text-[13px] font-medium text-emerald-800">
                  <CheckCircle2 size={15} />
                  Number attached. Next: pick your business template.
                </p>
                <Button onClick={() => navigate('/onboarding/template')} icon={<MessageSquare size={15} />}>
                  Choose template
                </Button>
              </div>
            </div>
          </Card>
        )}
      </main>
    </div>
  );
}
