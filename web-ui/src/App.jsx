import { useState } from 'react';
import Dashboard from './pages/Dashboard';
import Skills from './pages/Skills';
import Sessions from './pages/Sessions';
import Conversation from './pages/Conversation';
import Audit from './pages/Audit';
import { t, getDefaultLang, saveLang } from './i18n';

const NAV_IDS = ['dashboard', 'skills', 'sessions', 'audit'];

export default function App() {
  const [page, setPage] = useState('dashboard');
  const [activeSession, setActiveSession] = useState(null);
  const [lang, setLangState] = useState(getDefaultLang);

  function switchLang() {
    const next = lang === 'zh' ? 'en' : 'zh';
    setLangState(next);
    saveLang(next);
  }

  function openConversation(sessionId) {
    setActiveSession(sessionId);
    setPage('conversation');
  }

  function renderPage() {
    switch (page) {
      case 'dashboard': return <Dashboard onNavigate={setPage} lang={lang} />;
      case 'skills': return <Skills lang={lang} />;
      case 'sessions': return <Sessions onOpenChat={openConversation} lang={lang} />;
      case 'conversation': return <Conversation sessionId={activeSession} onBack={() => setPage('sessions')} lang={lang} />;
      case 'audit': return <Audit lang={lang} />;
      default: return <Dashboard onNavigate={setPage} lang={lang} />;
    }
  }

  return (
    <div className="min-h-screen bg-slate-900 text-slate-200">
      <nav className="bg-slate-800 border-b border-slate-700 px-4 py-3 flex items-center gap-4 md:gap-6 md:px-6">
        <h1 className="text-lg font-bold text-sky-400 mr-2 md:mr-4 cursor-pointer whitespace-nowrap" onClick={() => setPage('dashboard')}>
          Agent Runtime
        </h1>
        <div className="flex items-center gap-2 md:gap-4 flex-1 overflow-x-auto">
          {NAV_IDS.map(id => (
            <button
              key={id}
              onClick={() => setPage(id)}
              className={`px-3 py-1 rounded text-sm transition whitespace-nowrap ${page === id ? 'bg-sky-600 text-white' : 'text-slate-400 hover:text-white'}`}
            >
              {t(lang, `nav.${id}`)}
            </button>
          ))}
        </div>
        <button
          onClick={switchLang}
          className="px-2 py-1 rounded text-xs bg-slate-700 text-slate-300 hover:bg-slate-600 transition whitespace-nowrap"
        >
          {lang === 'zh' ? 'EN' : '中文'}
        </button>
      </nav>
      <main className="max-w-6xl mx-auto p-4 md:p-6">
        {renderPage()}
      </main>
    </div>
  );
}
