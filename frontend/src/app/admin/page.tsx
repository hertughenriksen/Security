"use client";
import { useEffect, useState } from 'react';
import Link from 'next/link';

export default function Admin() {
  const [config, setConfig] = useState<any>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetch('/api/config')
      .then(res => {
        if(!res.ok) throw new Error("Need full URL");
        return res.json();
      })
      .catch(() => {
        const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
        return fetch(`${apiUrl}/api/config`).then(res => res.json());
      })
      .then(data => setConfig({
        is_active: data.is_active ?? true,
        max_agents: data.max_agents ?? 4,
        target_theme: data.target_theme ?? '',
        max_repo_age_days: data.max_repo_age_days ?? 30,
        finder_model: data.finder_model ?? 'gpt-4o-mini',
        verifier_model: data.verifier_model ?? 'gpt-4o-mini',
        fixer_model: data.fixer_model ?? 'gpt-4o',
        use_verifier: data.use_verifier ?? true,
        github_token: data.github_token ?? '',
        openai_api_key: data.openai_api_key ?? '',
        anthropic_api_key: data.anthropic_api_key ?? '',
        gemini_api_key: data.gemini_api_key ?? '',
        groq_api_key: data.groq_api_key ?? ''
      }))
      .catch(console.error);
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    try {
      await fetch(`${apiUrl}/api/config`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ configs: config })
      });
      alert('Settings saved successfully!');
    } catch (e) {
      alert('Failed to save settings');
    }
    setSaving(false);
  };

  return (
    <main className="min-h-screen bg-black text-white p-8">
      <div className="max-w-3xl mx-auto space-y-8">
        <header className="flex justify-between items-center pb-8 border-b border-gray-800">
          <div>
            <h1 className="text-4xl font-bold text-white">Swarm Configuration</h1>
            <p className="text-gray-400 mt-2">Control multi-agent behavior and parameters</p>
          </div>
          <Link href="/" className="text-gray-300 hover:text-white px-4 py-2 rounded-lg hover:bg-gray-800 transition">Dashboard</Link>
        </header>

        <form onSubmit={handleSave} className="space-y-6 bg-gray-900 p-8 rounded-xl border border-gray-800">

          <div className="flex items-center justify-between border-b border-gray-800 pb-6">
            <div>
              <h3 className="text-lg font-medium">Master Switch</h3>
              <p className="text-sm text-gray-400">Turn the entire 24/7 scanning operation on or off.</p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" className="sr-only peer" checked={config.is_active || false} onChange={e => setConfig({...config, is_active: e.target.checked})} />
              <div className="w-14 h-7 bg-gray-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-0.5 after:left-[4px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-6 after:w-6 after:transition-all peer-checked:bg-green-500"></div>
            </label>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <label className="text-sm font-medium text-gray-300">Max Parallel Agents</label>
              <input type="number" min="1" max="20" value={config.max_agents || 4} onChange={e => setConfig({...config, max_agents: parseInt(e.target.value)})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white focus:ring-blue-500 focus:border-blue-500" />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-gray-300">Target Theme (Optional)</label>
              <input type="text" placeholder="e.g. react, blockchain, fastapi" value={config.target_theme || ''} onChange={e => setConfig({...config, target_theme: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white focus:ring-blue-500 focus:border-blue-500" />
              <p className="text-xs text-gray-500">Leave empty to find random popular repos.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-gray-300">Max Repo Age (Days)</label>
              <input type="number" value={config.max_repo_age_days || 30} onChange={e => setConfig({...config, max_repo_age_days: parseInt(e.target.value)})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white focus:ring-blue-500 focus:border-blue-500" />
            </div>

            <div className="flex items-center space-x-2 mt-8">
              <input type="checkbox" id="use_verifier" checked={config.use_verifier || false} onChange={e => setConfig({...config, use_verifier: e.target.checked})} className="w-4 h-4 text-blue-600 bg-gray-700 border-gray-600 rounded focus:ring-blue-500" />
              <label htmlFor="use_verifier" className="text-sm font-medium text-gray-300">Use Verifier Agent (reduces false positives)</label>
            </div>
          </div>

          <div className="pt-6 border-t border-gray-800">
            <h3 className="text-lg font-medium mb-4">Model Selection</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">Finder Model</label>
                <input type="text" value={config.finder_model || ''} onChange={e => setConfig({...config, finder_model: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white text-sm" />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">Verifier Model</label>
                <input type="text" value={config.verifier_model || ''} onChange={e => setConfig({...config, verifier_model: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white text-sm" disabled={!config.use_verifier} />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">Fixer Model (High IQ)</label>
                <input type="text" value={config.fixer_model || ''} onChange={e => setConfig({...config, fixer_model: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white text-sm" />
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-2">Supports any LiteLLM compatible string (e.g. gpt-4o, claude-3-haiku-20240307, ollama/llama3)</p>
          </div>

          <div className="pt-6 border-t border-gray-800">
            <h3 className="text-lg font-medium mb-4">API Keys & Credentials</h3>
            <p className="text-sm text-gray-400 mb-6">These are securely stored in your local database for the agent to use. No need to manage a .env file!</p>

            <div className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300 flex justify-between">
                    <span>GitHub Personal Access Token</span>
                    <span className="text-xs text-red-400">Required for forking & PRs</span>
                </label>
                <input type="password" placeholder="ghp_xxxxxxxxxxxx" value={config.github_token || ''} onChange={e => setConfig({...config, github_token: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white font-mono text-sm" />
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">OpenAI API Key</label>
                <input type="password" placeholder="sk-xxxxxxxxxxxx" value={config.openai_api_key || ''} onChange={e => setConfig({...config, openai_api_key: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white font-mono text-sm" />
              </div>

              <div className="space-y-2">
                <label className="text-sm font-medium text-gray-300">Anthropic API Key</label>
                <input type="password" placeholder="sk-ant-xxxxxxxxxxxx" value={config.anthropic_api_key || ''} onChange={e => setConfig({...config, anthropic_api_key: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white font-mono text-sm" />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <label className="text-sm font-medium text-gray-300">Google Gemini API Key</label>
                    <input type="password" placeholder="AIzaSy..." value={config.gemini_api_key || ''} onChange={e => setConfig({...config, gemini_api_key: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white font-mono text-sm" />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium text-gray-300">Groq API Key</label>
                    <input type="password" placeholder="gsk_..." value={config.groq_api_key || ''} onChange={e => setConfig({...config, groq_api_key: e.target.value})} className="w-full bg-black border border-gray-700 rounded-lg p-2.5 text-white font-mono text-sm" />
                  </div>
              </div>
            </div>
          </div>

          <div className="pt-6 flex justify-end">
            <button type="submit" disabled={saving} className="bg-blue-600 hover:bg-blue-700 text-white font-medium py-2.5 px-6 rounded-lg transition disabled:opacity-50">
              {saving ? 'Saving...' : 'Save Configuration'}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}
