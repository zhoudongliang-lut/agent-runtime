# API 参考文档

Base URL: `http://127.0.0.1:8420/api`

认证：当 `AGENT_API_TOKEN` 配置后，所有请求需携带 `Authorization: Bearer <token>` 头。

---

## 系统

### GET /health

健康检查。

**响应**

```json
{
  "status": "ok",
  "version": "0.1.0",
  "skills_loaded": 2,
  "active_sessions": 1
}
```

---

## 技能管理

### GET /skills

列出所有已注册技能。

**响应**

```json
{
  "skills": [
    {
      "name": "web_search",
      "version": "1.0.0",
      "description": "Search the web and fetch page content",
      "skill_type": "tool",
      "mode": "builtin",
      "enabled": true
    }
  ]
}
```

### POST /skills/scan

重新扫描 `skills/` 目录，注册新发现的技能。

**响应**

```json
{
  "registered": ["web_search", "code_exec", "example_rag"]
}
```

### POST /skills/{name}/enable

启用指定技能。

**响应**

```json
{
  "status": "enabled",
  "name": "web_search"
}
```

### POST /skills/{name}/disable

禁用指定技能。

**响应**

```json
{
  "status": "disabled",
  "name": "web_search"
}
```

---

## 会话管理

### POST /sessions

创建新的 Agent 会话。

**请求体**

```json
{
  "system_prompt": "You are a helpful assistant.",
  "skills": ["web_search"],
  "max_turns": 10
}
```

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| system_prompt | string | `""` | 系统提示词 |
| skills | string[] | `[]` | 关联的已启用技能 |
| max_turns | int | `30` | 最大对话轮次 |

**响应**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "system_prompt": "You are a helpful assistant.",
  "skills": ["web_search"],
  "max_turns": 10,
  "status": "active",
  "created_at": "2026-03-15T01:00:00"
}
```

### GET /sessions

列出所有会话（按创建时间倒序）。

**响应**

```json
{
  "sessions": [...]
}
```

### POST /sessions/{id}/query

向会话发送 prompt，返回 SSE 流式响应。

**请求体**

```json
{
  "prompt": "Search for the latest news about AI"
}
```

**响应** — `Content-Type: text/event-stream`

```
event: text
data: {"text": "I'll search for the latest AI news."}

event: tool_use
data: {"tool": "search_web", "tool_use_id": "tu_123", "input": {"query": "latest AI news"}}

event: tool_result
data: {"tool_use_id": "tu_123", "content": "[{\"title\":\"...\"}]", "is_error": false}

event: text
data: {"text": "Here are the latest AI news..."}

event: result
data: {"subtype": "success", "duration_ms": 5432, "num_turns": 2, "session_id": "sdk_session_id", "total_cost_usd": 0.005}

event: done
data: {}
```

SSE 事件类型：

| 事件 | 说明 |
|------|------|
| `text` | 文本输出片段 |
| `tool_use` | 工具调用请求 |
| `tool_result` | 工具调用结果 |
| `result` | 最终结果统计 |
| `done` | 流结束 |
| `error` | 错误信息 |

### GET /sessions/{id}/history

获取会话的完整对话历史。

**响应**

```json
{
  "session_id": "550e8400-...",
  "turns": [
    {
      "role": "user",
      "content": "Hello",
      "tool_calls": [],
      "created_at": "2026-03-15T01:00:00"
    },
    {
      "role": "assistant",
      "content": "Hi! How can I help you?",
      "tool_calls": [],
      "created_at": "2026-03-15T01:00:01"
    }
  ]
}
```

### DELETE /sessions/{id}

关闭并归档会话。

**响应**

```json
{
  "status": "closed",
  "session_id": "550e8400-..."
}
```

---

## 审计日志

### GET /audit

查询审计日志。

**查询参数**

| 参数 | 类型 | 说明 |
|------|------|------|
| session_id | string | 按会话过滤 |
| event_type | string | 按事件类型过滤 (tool_use 等) |
| limit | int | 最大返回条数（默认 100，上限 1000） |

**响应**

```json
{
  "entries": [
    {
      "id": 1,
      "session_id": "550e8400-...",
      "event_type": "tool_use",
      "tool_name": "search_web",
      "detail": {"tool": "search_web", "input": {"query": "AI news"}},
      "blocked": false,
      "created_at": "2026-03-15T01:00:00"
    }
  ]
}
```
