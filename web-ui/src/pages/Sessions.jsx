import { useState, useEffect } from 'react';
import { api } from '../api';
import { t } from '../i18n';

export default function Sessions({ onOpenChat, lang }) {
  const [sessions, setSessions] = useState([]);
  const [skills, setSkills] = useState([]);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ system_prompt: '', skills: [], max_turns: 30 });

  function load() {
    api.listSessions().then(d => setSessions(d.sessions)).catch(console.error);
    api.listSkills().then(d => setSkills(d.skills.filter(s => s.enabled))).catch(console.error);
  }

  useEffect(() => { load(); }, []);

  async function create() {
    try {
      const session = await api.createSession(form);
      setShowCreate(false);
      setForm({ system_prompt: '', skills: [], max_turns: 30 });
      load();
      onOpenChat(session.id);
    } catch (e) {
      alert(e.message);
    }
  }

  async function close(id) {
    await api.closeSession(id);
    load();
  }

  function toggleSkill(name) {
    setForm(f => ({
      ...f,
      skills: f.skills.includes(name) ? f.skills.filter(s => s !== name) : [...f.skills, name],
    }));
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">{t(lang, 'sessions.title')}</h2>
        <button onClick={() => setShowCreate(!showCreate)} className="px-4 py-2 bg-sky-600 hover:bg-sky-500 rounded text-sm transition">
          {t(lang, 'sessions.new')}
        </button>
      </div>

      {showCreate && (
        <div className="bg-slate-800 rounded-lg p-5 border border-slate-700 mb-6">
          <h3 className="font-semibold mb-3">{t(lang, 'sessions.create')}</h3>
          <div className="space-y-3">
            <div>
              <label className="text-sm text-slate-400 block mb-1">{t(lang, 'sessions.systemPrompt')}</label>
              <textarea
                value={form.system_prompt}
                onChange={e => setForm(f => ({ ...f, system_prompt: e.target.value }))}
                className="w-full bg-slate-700 rounded p-2 text-sm border border-slate-600 focus:border-sky-500 outline-none resize-y"
                rows={3}
                placeholder={t(lang, 'sessions.systemPromptPlaceholder')}
              />
            </div>
            <div>
              <label className="text-sm text-slate-400 block mb-1">{t(lang, 'sessions.skills')}</label>
              <div className="flex flex-wrap gap-2">
                {skills.map(s => (
                  <button
                    key={s.name}
                    onClick={() => toggleSkill(s.name)}
                    className={`px-3 py-1 rounded text-xs transition border ${
                      form.skills.includes(s.name)
                        ? 'bg-sky-600/30 border-sky-600 text-sky-300'
                        : 'bg-slate-700 border-slate-600 text-slate-400 hover:text-white'
                    }`}
                  >
                    {s.name}
                  </button>
                ))}
                {skills.length === 0 && <p className="text-xs text-slate-500">{t(lang, 'sessions.noSkills')}</p>}
              </div>
            </div>
            <div>
              <label className="text-sm text-slate-400 block mb-1">{t(lang, 'sessions.maxTurns')}</label>
              <input
                type="number"
                value={form.max_turns}
                onChange={e => setForm(f => ({ ...f, max_turns: parseInt(e.target.value) || 30 }))}
                className="bg-slate-700 rounded p-2 text-sm border border-slate-600 focus:border-sky-500 outline-none w-24"
              />
            </div>
            <button onClick={create} className="px-4 py-2 bg-green-600 hover:bg-green-500 rounded text-sm transition">
              {t(lang, 'sessions.createAndOpen')}
            </button>
          </div>
        </div>
      )}

      <div className="space-y-3">
        {sessions.map(s => (
          <div key={s.id} className="bg-slate-800 rounded-lg p-4 border border-slate-700 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span className={`w-2 h-2 rounded-full shrink-0 ${s.status === 'active' ? 'bg-green-400' : 'bg-slate-600'}`} />
                <span className="font-mono text-sm">{s.id.slice(0, 8)}...</span>
                <span className="text-xs text-slate-500">{s.status === 'active' ? t(lang, 'sessions.active') : t(lang, 'sessions.closed')}</span>
                <span className="text-xs text-slate-600">{new Date(s.created_at).toLocaleString()}</span>
              </div>
              {s.skills.length > 0 && (
                <div className="flex gap-1 mt-1 flex-wrap">
                  {s.skills.map(sk => <span key={sk} className="text-xs bg-slate-700 px-2 py-0.5 rounded text-slate-400">{sk}</span>)}
                </div>
              )}
            </div>
            <div className="flex gap-2 shrink-0">
              {s.status === 'active' && (
                <button onClick={() => onOpenChat(s.id)} className="px-3 py-1 bg-sky-600/20 text-sky-400 rounded text-sm hover:bg-sky-600/30 transition">
                  {t(lang, 'sessions.chat')}
                </button>
              )}
              {s.status === 'active' && (
                <button onClick={() => close(s.id)} className="px-3 py-1 bg-red-600/20 text-red-400 rounded text-sm hover:bg-red-600/30 transition">
                  {t(lang, 'sessions.close')}
                </button>
              )}
            </div>
          </div>
        ))}
        {sessions.length === 0 && (
          <p className="text-slate-500 text-center py-8">{t(lang, 'sessions.empty')}</p>
        )}
      </div>
    </div>
  );
}
