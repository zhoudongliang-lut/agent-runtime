import { useState, useEffect, useRef } from 'react';
import { api, querySSE } from '../api';
import { t } from '../i18n';

export default function Conversation({ sessionId, onBack, lang }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    if (sessionId) {
      api.getHistory(sessionId).then(d => {
        setMessages(d.turns.map(t => ({
          role: t.role,
          content: t.content,
          toolCalls: t.tool_calls,
        })));
      }).catch(console.error);
    }
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function send() {
    if (!input.trim() || streaming) return;
    const prompt = input.trim();
    setInput('');
    setMessages(m => [...m, { role: 'user', content: prompt }]);
    setStreaming(true);

    let assistantText = '';
    let toolCalls = [];
    setMessages(m => [...m, { role: 'assistant', content: '', toolCalls: [], streaming: true }]);

    try {
      await querySSE(sessionId, prompt, (event) => {
        const type = event._eventType;
        if (type === 'text') {
          assistantText += event.text;
          setMessages(m => {
            const updated = [...m];
            const last = updated[updated.length - 1];
            if (last?.streaming) {
              updated[updated.length - 1] = { ...last, content: assistantText };
            }
            return updated;
          });
        } else if (type === 'tool_use') {
          toolCalls.push(event);
          setMessages(m => {
            const updated = [...m];
            const last = updated[updated.length - 1];
            if (last?.streaming) {
              updated[updated.length - 1] = { ...last, toolCalls: [...toolCalls] };
            }
            return updated;
          });
        } else if (type === 'result') {
          assistantText += event.result || '';
          setMessages(m => {
            const updated = [...m];
            const last = updated[updated.length - 1];
            if (last?.streaming) {
              updated[updated.length - 1] = { ...last, content: assistantText || last.content };
            }
            return updated;
          });
        }
      });
    } catch (e) {
      setMessages(m => [...m.slice(0, -1), { role: 'error', content: e.message }]);
    }

    setMessages(m => {
      const updated = [...m];
      const last = updated[updated.length - 1];
      if (last?.streaming) {
        const { streaming: _, ...rest } = last;
        updated[updated.length - 1] = rest;
      }
      return updated;
    });
    setStreaming(false);
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      <div className="flex items-center gap-3 mb-4">
        <button onClick={onBack} className="text-slate-400 hover:text-white text-sm">&larr; {t(lang, 'conversation.back')}</button>
        <span className="font-mono text-sm text-slate-500">{sessionId?.slice(0, 8)}...</span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-2">
        {messages.map((m, i) => (
          <MessageBubble key={i} message={m} />
        ))}
        <div ref={bottomRef} />
      </div>

      <div className="flex gap-2">
        <textarea
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={t(lang, 'conversation.placeholder')}
          className="flex-1 bg-slate-800 rounded-lg p-3 text-sm border border-slate-700 focus:border-sky-500 outline-none resize-none"
          rows={2}
          disabled={streaming}
        />
        <button
          onClick={send}
          disabled={streaming || !input.trim()}
          className="px-6 bg-sky-600 hover:bg-sky-500 disabled:bg-slate-700 disabled:text-slate-500 rounded-lg text-sm transition self-end py-3"
        >
          {streaming ? '...' : t(lang, 'conversation.send')}
        </button>
      </div>
    </div>
  );
}

function MessageBubble({ message }) {
  const isUser = message.role === 'user';
  const isError = message.role === 'error';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[85%] rounded-lg p-3 text-sm ${
        isUser ? 'bg-sky-600/30 border border-sky-600/30' :
        isError ? 'bg-red-600/20 border border-red-600/30 text-red-300' :
        'bg-slate-800 border border-slate-700'
      }`}>
        {message.content && (
          <div className="whitespace-pre-wrap break-words">{message.content}</div>
        )}
        {message.toolCalls?.length > 0 && (
          <div className="mt-2 space-y-1">
            {message.toolCalls.map((tc, i) => (
              <div key={i} className="text-xs bg-slate-900/50 rounded p-2 border border-slate-700">
                <span className="text-amber-400 font-mono">{tc.tool}</span>
                {tc.input && (
                  <pre className="text-slate-500 mt-1 overflow-x-auto text-xs">{JSON.stringify(tc.input, null, 2)}</pre>
                )}
              </div>
            ))}
          </div>
        )}
        {message.streaming && <span className="inline-block w-2 h-4 bg-sky-400 animate-pulse ml-1" />}
      </div>
    </div>
  );
}
