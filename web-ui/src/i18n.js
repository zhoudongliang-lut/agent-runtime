const messages = {
  zh: {
    nav: { dashboard: '仪表盘', skills: '技能', sessions: '会话', audit: '审计日志' },
    dashboard: {
      title: '仪表盘',
      status: '状态',
      online: '在线',
      loading: '加载中...',
      skillsLoaded: '已加载技能',
      activeSessions: '活跃会话',
      enabledSkills: '已启用技能',
      noSkills: '暂无启用的技能。',
      goToSkills: '去启用',
      quickActions: '快捷操作',
      newSession: '新建会话',
      manageSkills: '管理技能',
      viewAudit: '查看审计日志',
    },
    skills: {
      title: '技能',
      scan: '扫描目录',
      enable: '启用',
      disable: '禁用',
      empty: '未发现技能，点击"扫描目录"发现技能。',
    },
    sessions: {
      title: '会话',
      new: '新建会话',
      create: '创建会话',
      systemPrompt: '系统提示词',
      systemPromptPlaceholder: '你是一个有用的助手...',
      skills: '技能',
      noSkills: '暂无已启用技能，请先启用。',
      maxTurns: '最大轮次',
      createAndOpen: '创建并打开',
      chat: '对话',
      close: '关闭',
      empty: '暂无会话。',
      active: '活跃',
      closed: '已关闭',
    },
    conversation: {
      back: '返回',
      placeholder: '输入消息...',
      send: '发送',
    },
    audit: {
      title: '审计日志',
      filterSession: '按会话 ID 过滤...',
      allEvents: '全部事件',
      search: '搜索',
      time: '时间',
      session: '会话',
      event: '事件',
      tool: '工具',
      blocked: '拦截',
      detail: '详情',
      blockedLabel: '已拦截',
      empty: '暂无审计记录。',
    },
  },
  en: {
    nav: { dashboard: 'Dashboard', skills: 'Skills', sessions: 'Sessions', audit: 'Audit' },
    dashboard: {
      title: 'Dashboard',
      status: 'Status',
      online: 'Online',
      loading: 'Loading...',
      skillsLoaded: 'Skills Loaded',
      activeSessions: 'Active Sessions',
      enabledSkills: 'Enabled Skills',
      noSkills: 'No skills enabled.',
      goToSkills: 'Go to Skills',
      quickActions: 'Quick Actions',
      newSession: 'New Session',
      manageSkills: 'Manage Skills',
      viewAudit: 'View Audit Log',
    },
    skills: {
      title: 'Skills',
      scan: 'Scan Directory',
      enable: 'Enable',
      disable: 'Disable',
      empty: 'No skills found. Click "Scan Directory" to discover skills.',
    },
    sessions: {
      title: 'Sessions',
      new: 'New Session',
      create: 'Create Session',
      systemPrompt: 'System Prompt',
      systemPromptPlaceholder: 'You are a helpful assistant...',
      skills: 'Skills',
      noSkills: 'No enabled skills. Enable some first.',
      maxTurns: 'Max Turns',
      createAndOpen: 'Create & Open',
      chat: 'Chat',
      close: 'Close',
      empty: 'No sessions yet.',
      active: 'active',
      closed: 'closed',
    },
    conversation: {
      back: 'Back',
      placeholder: 'Type your message...',
      send: 'Send',
    },
    audit: {
      title: 'Audit Log',
      filterSession: 'Filter by session ID...',
      allEvents: 'All events',
      search: 'Search',
      time: 'Time',
      session: 'Session',
      event: 'Event',
      tool: 'Tool',
      blocked: 'Blocked',
      detail: 'Detail',
      blockedLabel: 'BLOCKED',
      empty: 'No audit entries yet.',
    },
  },
};

export function getDefaultLang() {
  const saved = localStorage.getItem('agent-runtime-lang');
  if (saved) return saved;
  return navigator.language.startsWith('zh') ? 'zh' : 'en';
}

export function saveLang(lang) {
  localStorage.setItem('agent-runtime-lang', lang);
}

export function t(lang, path) {
  const keys = path.split('.');
  let obj = messages[lang] || messages.en;
  for (const k of keys) {
    obj = obj?.[k];
  }
  return obj || path;
}
