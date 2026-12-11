import { useState } from 'react';
import { FlaskConical, Image as ImageIcon, Send } from 'lucide-react';
import { ApiError, sendSimulatorMedia, sendSimulatorMessage } from '../api/client';
import { Button, Card, Field, InlineError } from '../components/ui';

export function SimulatorPanel({ onSent }: { onSent: () => void }) {
  const [fromName, setFromName] = useState('Made-up Customer');
  const [fromPhone, setFromPhone] = useState('+92 300 0000000');
  const [text, setText] = useState('');
  const [caption, setCaption] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null);

  const sendText = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!text.trim()) {
      setError('Write a message first.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await sendSimulatorMessage({
        from_name: fromName.trim() || 'Made-up Customer',
        from_phone: fromPhone.trim() || '+92 300 0000000',
        text: text.trim()
      });
      setText('');
      setSent('Message injected. The agent is working on it.');
      onSent();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not send the demo message.');
    } finally {
      setBusy(false);
    }
  };

  const sendImage = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file) {
      setError('Choose an image first.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await sendSimulatorMedia({
        file,
        from_name: fromName.trim() || 'Made-up Customer',
        from_phone: fromPhone.trim() || '+92 300 0000000',
        caption: caption.trim() || undefined
      });
      setFile(null);
      setCaption('');
      setSent('Image injected. Watch the agent read it and adjust stock.');
      onSent();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not send the demo image.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card
      title="Demo simulator"
      subtitle="Injects made-up customers into the same inbound pipeline as real WhatsApp messages"
      className="border-amber-200 bg-amber-50/40"
    >
      <p className="mb-4 flex items-start gap-2 rounded-lg bg-amber-100 px-3 py-2 text-[13px] font-medium text-amber-900">
        <FlaskConical size={15} className="mt-0.5 shrink-0" />
        Demo tool. The name and phone number you type are invented by you and are never real customer
        data.
      </p>

      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Customer name" value={fromName} onChange={(event) => setFromName(event.target.value)} />
        <Field
          label="Customer phone"
          value={fromPhone}
          onChange={(event) => setFromPhone(event.target.value)}
        />
      </div>

      <form onSubmit={sendText} className="mt-4 space-y-3 border-t border-amber-200 pt-4">
        <label className="block">
          <span className="block text-[13px] font-medium text-slate-700">Message</span>
          <textarea
            value={text}
            rows={3}
            onChange={(event) => setText(event.target.value)}
            placeholder="Assalam o Alaikum, do you have atta in stock?"
            className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
          />
        </label>
        <Button type="submit" size="sm" loading={busy} icon={<Send size={15} />}>
          Send as customer
        </Button>
      </form>

      <form onSubmit={sendImage} className="mt-4 space-y-3 border-t border-amber-200 pt-4">
        <label className="block">
          <span className="block text-[13px] font-medium text-slate-700">Image from a customer</span>
          <input
            type="file"
            accept="image/*"
            onChange={(event) => setFile(event.target.files && event.target.files[0] ? event.target.files[0] : null)}
            className="mt-1.5 block w-full text-[13px] text-slate-600 file:mr-3 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:py-1.5 file:text-[13px] file:font-medium file:text-slate-700"
          />
        </label>
        <label className="block">
          <span className="block text-[13px] font-medium text-slate-700">Caption</span>
          <input
            value={caption}
            onChange={(event) => setCaption(event.target.value)}
            placeholder="Here is my shop list"
            className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-1 focus:ring-emerald-600"
          />
        </label>
        <Button type="submit" size="sm" variant="secondary" loading={busy} icon={<ImageIcon size={15} />}>
          Send image as customer
        </Button>
      </form>

      <InlineError message={error} />
      {sent && (
        <p className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-[13px] font-medium text-emerald-800">
          {sent}
        </p>
      )}
    </Card>
  );
}
