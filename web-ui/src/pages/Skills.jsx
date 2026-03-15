import { useState, useEffect } from 'react';
import { api } from '../api';
import { t } from '../i18n';

export default function Skills({ lang }) {
  const [skills, setSkills] = useState([]);
  const [loading, setLoading] = useState({});

  function load() {
    api.listSkills().then(d => setSkills(d.skills)).catch(console.error);
  }

  useEffect(() => { load(); }, []);

  async function toggle(name, enabled) {
    setLoading(l => ({ ...l, [name]: true }));
    try {
      if (enabled) {
        await api.disableSkill(name);
      } else {
        await api.enableSkill(name);
      }
      load();
    } catch (e) {
      alert(e.message);
    } finally {
      setLoading(l => ({ ...l, [name]: false }));
    }
  }

  async function scan() {
    await api.scanSkills();
    load();
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">{t(lang, 'skills.title')}</h2>
        <button onClick={scan} className="px-4 py-2 bg-sky-600 hover:bg-sky-500 rounded text-sm transition">
          {t(lang, 'skills.scan')}
        </button>
      </div>

      <div className="space-y-3">
        {skills.map(s => (
          <div key={s.name} className="bg-slate-800 rounded-lg p-4 border border-slate-700 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span className={`w-2 h-2 rounded-full shrink-0 ${s.enabled ? 'bg-green-400' : 'bg-slate-600'}`} />
                <span className="font-semibold">{s.name}</span>
                <span className="text-xs text-slate-500 bg-slate-700 px-2 py-0.5 rounded">{s.mode}</span>
                <span className="text-xs text-slate-500 bg-slate-700 px-2 py-0.5 rounded">{s.skill_type}</span>
                <span className="text-xs text-slate-600">v{s.version}</span>
              </div>
              <p className="text-sm text-slate-400 mt-1 truncate">{s.description}</p>
            </div>
            <button
              onClick={() => toggle(s.name, s.enabled)}
              disabled={loading[s.name]}
              className={`px-4 py-1.5 rounded text-sm transition shrink-0 ${
                s.enabled
                  ? 'bg-red-600/20 text-red-400 hover:bg-red-600/30 border border-red-600/30'
                  : 'bg-green-600/20 text-green-400 hover:bg-green-600/30 border border-green-600/30'
              }`}
            >
              {loading[s.name] ? '...' : s.enabled ? t(lang, 'skills.disable') : t(lang, 'skills.enable')}
            </button>
          </div>
        ))}
        {skills.length === 0 && (
          <p className="text-slate-500 text-center py-8">{t(lang, 'skills.empty')}</p>
        )}
      </div>
    </div>
  );
}
