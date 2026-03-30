import { useState, useEffect } from 'react';
import { Save, Loader2, CheckCircle, AlertCircle } from 'lucide-react';
import * as api from '../api/client';
import type { Settings } from '../types';

const AI_PROVIDERS = ['ollama', 'openai', 'anthropic', 'bedrock', 'custom'];
const EMBED_PROVIDERS = ['local', 'openai', 'ollama'];

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings>({
    ai_provider: '',
    ai_model: '',
    ai_api_base: '',
    ai_api_key: '',
    embeddings_provider: '',
    embeddings_model: '',
    auto_link: true,
    auto_tag: true,
    meeting_intelligence: false,
    weekly_digest: false,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<'idle' | 'success' | 'error'>('idle');

  useEffect(() => {
    api.getSettings()
      .then((s) => setSettings((prev) => ({ ...prev, ...s })))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setSaveStatus('idle');
    try {
      await api.updateSettings(settings);
      setSaveStatus('success');
      setTimeout(() => setSaveStatus('idle'), 3000);
    } catch {
      setSaveStatus('error');
    } finally {
      setSaving(false);
    }
  };

  const update = (field: keyof Settings, value: string | boolean) => {
    setSettings((prev) => ({ ...prev, [field]: value }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 size={24} className="text-[#6366f1] animate-spin" />
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-[#e4e5ea]">Settings</h1>
        <p className="text-sm text-[#8b8fa3] mt-1">Configure your Anvaya instance</p>
      </div>

      {/* AI Provider */}
      <section className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-6 space-y-5">
        <h2 className="text-sm font-semibold text-[#e4e5ea] uppercase tracking-wider">AI Provider</h2>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-[#8b8fa3] mb-1.5">Provider</label>
            <select
              value={settings.ai_provider}
              onChange={(e) => update('ai_provider', e.target.value)}
              className="w-full bg-[#0f1117] border border-[#2e3144] rounded-lg px-3 py-2.5 text-sm text-[#e4e5ea] focus:outline-none focus:border-[#6366f1]"
            >
              <option value="">Select provider</option>
              {AI_PROVIDERS.map((p) => (
                <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-[#8b8fa3] mb-1.5">Model</label>
            <input
              type="text"
              value={settings.ai_model}
              onChange={(e) => update('ai_model', e.target.value)}
              placeholder="e.g., gpt-4, llama3"
              className="w-full bg-[#0f1117] border border-[#2e3144] rounded-lg px-3 py-2.5 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3]/50 focus:outline-none focus:border-[#6366f1]"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs text-[#8b8fa3] mb-1.5">API Base URL</label>
          <input
            type="text"
            value={settings.ai_api_base}
            onChange={(e) => update('ai_api_base', e.target.value)}
            placeholder="http://localhost:11434"
            className="w-full bg-[#0f1117] border border-[#2e3144] rounded-lg px-3 py-2.5 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3]/50 focus:outline-none focus:border-[#6366f1]"
          />
        </div>

        <div>
          <label className="block text-xs text-[#8b8fa3] mb-1.5">API Key</label>
          <input
            type="password"
            value={settings.ai_api_key || ''}
            onChange={(e) => update('ai_api_key', e.target.value)}
            placeholder="sk-..."
            className="w-full bg-[#0f1117] border border-[#2e3144] rounded-lg px-3 py-2.5 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3]/50 focus:outline-none focus:border-[#6366f1]"
          />
        </div>

        {/* Connection status */}
        <div className="flex items-center gap-2 pt-2">
          {settings.ai_provider && settings.ai_model ? (
            <>
              <div className="w-2 h-2 rounded-full bg-[#22c55e]" />
              <span className="text-xs text-[#22c55e]">Configured</span>
            </>
          ) : (
            <>
              <div className="w-2 h-2 rounded-full bg-[#8b8fa3]" />
              <span className="text-xs text-[#8b8fa3]">Not configured</span>
            </>
          )}
        </div>
      </section>

      {/* Embeddings */}
      <section className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-6 space-y-5">
        <h2 className="text-sm font-semibold text-[#e4e5ea] uppercase tracking-wider">Embeddings</h2>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-[#8b8fa3] mb-1.5">Provider</label>
            <select
              value={settings.embeddings_provider}
              onChange={(e) => update('embeddings_provider', e.target.value)}
              className="w-full bg-[#0f1117] border border-[#2e3144] rounded-lg px-3 py-2.5 text-sm text-[#e4e5ea] focus:outline-none focus:border-[#6366f1]"
            >
              <option value="">Select provider</option>
              {EMBED_PROVIDERS.map((p) => (
                <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-[#8b8fa3] mb-1.5">Model</label>
            <input
              type="text"
              value={settings.embeddings_model}
              onChange={(e) => update('embeddings_model', e.target.value)}
              placeholder="e.g., nomic-embed-text"
              className="w-full bg-[#0f1117] border border-[#2e3144] rounded-lg px-3 py-2.5 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3]/50 focus:outline-none focus:border-[#6366f1]"
            />
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-6 space-y-4">
        <h2 className="text-sm font-semibold text-[#e4e5ea] uppercase tracking-wider">Features</h2>

        {[
          { key: 'auto_link' as const, label: 'Auto-link notes', desc: 'Automatically discover connections between notes' },
          { key: 'auto_tag' as const, label: 'Auto-tag notes', desc: 'Let AI suggest tags for your notes' },
          { key: 'meeting_intelligence' as const, label: 'Meeting intelligence', desc: 'Extract action items and key points from meeting notes' },
          { key: 'weekly_digest' as const, label: 'Weekly digest', desc: 'Generate a weekly summary of your notes' },
        ].map(({ key, label, desc }) => (
          <div key={key} className="flex items-center justify-between py-2">
            <div>
              <div className="text-sm text-[#e4e5ea]">{label}</div>
              <div className="text-xs text-[#8b8fa3] mt-0.5">{desc}</div>
            </div>
            <button
              onClick={() => update(key, !settings[key])}
              className={`relative w-11 h-6 rounded-full transition-colors ${
                settings[key] ? 'bg-[#6366f1]' : 'bg-[#2e3144]'
              }`}
            >
              <div
                className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
                  settings[key] ? 'left-6' : 'left-1'
                }`}
              />
            </button>
          </div>
        ))}
      </section>

      {/* Save */}
      <div className="flex items-center gap-3">
        <button
          onClick={handleSave}
          disabled={saving}
          className="flex items-center gap-2 px-6 py-3 rounded-xl bg-[#6366f1] text-white text-sm font-medium hover:bg-[#5558e6] transition-colors disabled:opacity-50"
        >
          {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
          Save Settings
        </button>

        {saveStatus === 'success' && (
          <span className="flex items-center gap-1.5 text-sm text-[#22c55e]">
            <CheckCircle size={16} /> Saved successfully
          </span>
        )}
        {saveStatus === 'error' && (
          <span className="flex items-center gap-1.5 text-sm text-[#ef4444]">
            <AlertCircle size={16} /> Failed to save
          </span>
        )}
      </div>
    </div>
  );
}
