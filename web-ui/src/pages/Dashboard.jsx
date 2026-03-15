import { useState, useEffect } from 'react';
import { api } from '../api';
import { t } from '../i18n';

export default function Dashboard({ onNavigate, lang }) {
  const [health, setHealth] = useState(null);
  const [skills, setSkills] = useState([]);

  useEffect(() => {
    api.health().then(setHealth).catch(console.error);
    api.listSkills().then(d => setSkills(d.skills)).catch(console.error);
  }, []);

  const enabledSkills = skills.filter(s => s.enabled);

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">{t(lang, 'dashboard.title')}</h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <Card title={t(lang, 'dashboard.status')} value={health?.status === 'ok' ? t(lang, 'dashboard.online') : t(lang, 'dashboard.loading')} color="text-green-400" />
        <Card title={t(lang, 'dashboard.skillsLoaded')} value={health?.skills_loaded ?? '-'} color="text-sky-400" />
        <Card title={t(lang, 'dashboard.activeSessions')} value={health?.active_sessions ?? '-'} color="text-amber-400" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-slate-800 rounded-lg p-5 border border-slate-700">
          <h3 className="text-lg font-semibold mb-3">{t(lang, 'dashboard.enabledSkills')}</h3>
          {enabledSkills.length === 0 ? (
            <p className="text-slate-500 text-sm">{t(lang, 'dashboard.noSkills')} <button onClick={() => onNavigate('skills')} className="text-sky-400 hover:underline">{t(lang, 'dashboard.goToSkills')}</button></p>
          ) : (
            <ul className="space-y-2">
              {enabledSkills.map(s => (
                <li key={s.name} className="flex items-center gap-2 text-sm">
                  <span className="w-2 h-2 rounded-full bg-green-400 shrink-0" />
                  <span className="font-medium">{s.name}</span>
                  <span className="text-slate-500 truncate">{s.description}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-slate-800 rounded-lg p-5 border border-slate-700">
          <h3 className="text-lg font-semibold mb-3">{t(lang, 'dashboard.quickActions')}</h3>
          <div className="space-y-2">
            <button onClick={() => onNavigate('sessions')} className="w-full text-left px-4 py-2 rounded bg-slate-700 hover:bg-slate-600 text-sm transition">
              {t(lang, 'dashboard.newSession')}
            </button>
            <button onClick={() => onNavigate('skills')} className="w-full text-left px-4 py-2 rounded bg-slate-700 hover:bg-slate-600 text-sm transition">
              {t(lang, 'dashboard.manageSkills')}
            </button>
            <button onClick={() => onNavigate('audit')} className="w-full text-left px-4 py-2 rounded bg-slate-700 hover:bg-slate-600 text-sm transition">
              {t(lang, 'dashboard.viewAudit')}
            </button>
          </div>
        </div>
      </div>

      {health && (
        <p className="text-xs text-slate-600 mt-6">Agent Runtime v{health.version}</p>
      )}
    </div>
  );
}

function Card({ title, value, color }) {
  return (
    <div className="bg-slate-800 rounded-lg p-5 border border-slate-700">
      <p className="text-sm text-slate-400 mb-1">{title}</p>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
    </div>
  );
}
