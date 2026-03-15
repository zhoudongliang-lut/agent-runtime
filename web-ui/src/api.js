const BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json();
}

export const api = {
  health: () => request('/health'),
  listSkills: () => request('/skills'),
  scanSkills: () => request('/skills/scan', { method: 'POST' }),
  enableSkill: (name) => request(`/skills/${name}/enable`, { method: 'POST' }),
  disableSkill: (name) => request(`/skills/${name}/disable`, { method: 'POST' }),
  createSession: (data) => request('/sessions', { method: 'POST', body: JSON.stringify(data) }),
  listSessions: () => request('/sessions'),
  closeSession: (id) => request(`/sessions/${id}`, { method: 'DELETE' }),
  getHistory: (id) => request(`/sessions/${id}/history`),
  listAudit: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/audit${qs ? '?' + qs : ''}`);
  },
};

export function querySSE(sessionId, prompt, onEvent) {
  return new Promise((resolve, reject) => {
    fetch(`${BASE}/sessions/${sessionId}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
    }).then(res => {
      if (!res.ok) {
        reject(new Error(`${res.status}`));
        return;
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      function read() {
        reader.read().then(({ done, value }) => {
          if (done) { resolve(); return; }
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';
          for (const line of lines) {
            if (line.startsWith('event:')) {
              const eventType = line.slice(6).trim();
              onEvent._nextType = eventType;
            } else if (line.startsWith('data:')) {
              const data = line.slice(5).trim();
              try {
                const parsed = JSON.parse(data);
                parsed._eventType = onEvent._nextType || 'message';
                onEvent(parsed);
              } catch {}
            }
          }
          read();
        }).catch(reject);
      }
      read();
    }).catch(reject);
  });
}
