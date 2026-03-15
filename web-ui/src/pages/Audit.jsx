import { useState, useEffect } from 'react';
import { api } from '../api';
import { t } from '../i18n';

export default function Audit({ lang }) {
  const [entries, setEntries] = useState([]);
  const [filter, setFilter] = useState({ session_id: '', event_type: '' });

  function load() {
    const params = {};
    if (filter.session_id) params.session_id = filter.session_id;
    if (filter.event_type) params.event_type = filter.event_type;
    api.listAudit(params).then(d => setEntries(d.entries)).catch(console.error);
  }

  useEffect(() => { load(); }, []);

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">{t(lang, 'audit.title')}</h2>

      <div className="flex flex-col md:flex-row gap-3 mb-4">
        <input
          placeholder={t(lang, 'audit.filterSession')}
          value={filter.session_id}
          onChange={e => setFilter(f => ({ ...f, session_id: e.target.value }))}
          className="bg-slate-800 rounded px-3 py-1.5 text-sm border border-slate-700 focus:border-sky-500 outline-none flex-1"
        />
        <div className="flex gap-3">
          <select
            value={filter.event_type}
            onChange={e => setFilter(f => ({ ...f, event_type: e.target.value }))}
            className="bg-slate-800 rounded px-3 py-1.5 text-sm border border-slate-700 focus:border-sky-500 outline-none"
          >
            <option value="">{t(lang, 'audit.allEvents')}</option>
            <option value="tool_use">tool_use</option>
            <option value="session_create">session_create</option>
            <option value="session_close">session_close</option>
          </select>
          <button onClick={load} className="px-4 py-1.5 bg-sky-600 hover:bg-sky-500 rounded text-sm transition">
            {t(lang, 'audit.search')}
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-700 text-slate-400 text-left">
              <th className="py-2 px-3">{t(lang, 'audit.time')}</th>
              <th className="py-2 px-3">{t(lang, 'audit.session')}</th>
              <th className="py-2 px-3">{t(lang, 'audit.event')}</th>
              <th className="py-2 px-3">{t(lang, 'audit.tool')}</th>
              <th className="py-2 px-3">{t(lang, 'audit.blocked')}</th>
              <th className="py-2 px-3">{t(lang, 'audit.detail')}</th>
            </tr>
          </thead>
          <tbody>
            {entries.map(e => (
              <tr key={e.id} className={`border-b border-slate-800 ${e.blocked ? 'bg-red-900/10' : ''}`}>
                <td className="py-2 px-3 text-xs text-slate-500 whitespace-nowrap">
                  {new Date(e.created_at).toLocaleString()}
                </td>
                <td className="py-2 px-3 font-mono text-xs">{e.session_id.slice(0, 8)}</td>
                <td className="py-2 px-3">
                  <span className="text-xs bg-slate-700 px-2 py-0.5 rounded">{e.event_type}</span>
                </td>
                <td className="py-2 px-3 font-mono text-xs text-amber-400">{e.tool_name || '-'}</td>
                <td className="py-2 px-3">
                  {e.blocked && <span className="text-xs text-red-400">{t(lang, 'audit.blockedLabel')}</span>}
                </td>
                <td className="py-2 px-3 text-xs text-slate-500 max-w-xs truncate">
                  {JSON.stringify(e.detail).slice(0, 100)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {entries.length === 0 && (
          <p className="text-slate-500 text-center py-8">{t(lang, 'audit.empty')}</p>
        )}
      </div>
    </div>
  );
}
