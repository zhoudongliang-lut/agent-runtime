# Agent Runtime 技术架构文档

## 1. 项目概述

Agent Runtime 是一个轻量级 Agent 运行平台，基于 Claude Agent SDK (Python) 构建，支持部署和扩展不同的 Skill 技能。

### 设计目标

| 维度 | 目标 |
|------|------|
| 轻量 | 总依赖 ~65MB（对比 OpenClaw 的 1.4GB） |
| 安全 | 4 层防御架构，避免 OpenClaw 的 CVE 问题 |
| 简单 | 单进程部署，无需 IM Channel |
| 灵活 | 混合 Skill 模式（内置 + 第三方进程隔离） |

### 目标用户

自用/小团队内部，通过 REST API + Web UI 交互。

---

## 2. 项目结构

```
agent-runtime/
├── pyproject.toml                     # 项目配置 + 依赖
├── Dockerfile                         # 单容器部署
├── src/
│   └── agent_runtime/
│       ├── __init__.py                # 版本号
│       ├── __main__.py                # 入口: python -m agent_runtime
│       ├── app.py                     # FastAPI 应用工厂 + lifespan
│       ├── config.py                  # pydantic-settings 配置
│       ├── deps.py                    # 依赖注入（单例管理）
│       ├── core/
│       │   ├── registry.py            # SkillRegistry — 技能注册/发现/生命周期
│       │   ├── loader.py              # SkillLoader — 加载 builtin/external 技能
│       │   ├── engine.py              # AgentEngine — 封装 Claude SDK 交互
│       │   ├── session_store.py       # SessionStore — 会话持久化
│       │   ├── hooks.py               # SecurityHookFactory — BashGuard 安全钩子
│       │   └── skill_package.py       # SkillPackage — 解析 skill.yaml
│       ├── api/
│       │   ├── router.py              # 顶层路由聚合
│       │   ├── auth.py                # Bearer Token 认证
│       │   ├── skills.py              # /api/skills 端点
│       │   ├── sessions.py            # /api/sessions 端点
│       │   ├── audit_api.py           # /api/audit 端点
│       │   └── system.py              # /api/health 端点
│       ├── models/
│       │   ├── db.py                  # SQLite 异步引擎 (aiosqlite)
│       │   ├── tables.py              # ORM 表定义 (4 张表)
│       │   └── schemas.py             # Pydantic 请求/响应模型
│       ├── security/
│       │   ├── permissions.py         # SkillPermissionPolicy
│       │   ├── sandbox.py             # Bash 命令沙箱验证
│       │   └── audit.py               # AuditLogger
│       └── web/
│           ├── ui.py                  # SPA 静态文件服务
│           └── static/                # 构建后的前端资源
├── skills/                            # 默认技能包目录
│   ├── builtin_web_search/            # 网页搜索技能
│   ├── builtin_code_exec/             # 代码执行技能
│   └── example_rag/                   # 文档检索示例技能
├── web-ui/                            # React 前端源码
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── api.js                     # API 客户端 + SSE 流处理
│       ├── App.jsx                    # 路由 + 导航
│       └── pages/
│           ├── Dashboard.jsx          # 仪表盘
│           ├── Skills.jsx             # 技能管理
│           ├── Sessions.jsx           # 会话管理
│           ├── Conversation.jsx       # 对话界面（SSE 流式）
│           └── Audit.jsx              # 审计日志
├── docs/                              # 技术文档
└── tests/                             # 测试
```

---

## 3. 核心模块设计

### 3.1 config.py — 配置管理

基于 `pydantic-settings`，所有配置通过 `AGENT_` 前缀的环境变量注入：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `AGENT_HOST` | `127.0.0.1` | 监听地址 |
| `AGENT_PORT` | `8420` | 监听端口 |
| `AGENT_API_TOKEN` | `""` | API 认证 Token（空则禁用认证） |
| `AGENT_SKILLS_DIR` | `./skills` | 技能包扫描目录 |
| `AGENT_DATA_DIR` | `./data` | 数据存储目录（SQLite） |
| `AGENT_MODEL` | `claude-sonnet-4-20250514` | Claude 模型 |
| `AGENT_DEFAULT_MAX_TURNS` | `30` | 默认最大对话轮次 |
| `AGENT_DEFAULT_PERMISSION_MODE` | `acceptEdits` | SDK 权限模式 |

### 3.2 skill_package.py — Skill 包规范

每个 Skill 是 `skills/` 下的一个目录，包含：

```
skills/<name>/
├── skill.yaml          # 必须: 清单文件
├── SKILL.md            # 推荐: LLM 使用说明（注入 system_prompt）
├── tools.py            # builtin 模式: Python 工具函数
├── server.py           # external 模式: MCP Server 入口
└── requirements.txt    # 可选: Python 依赖
```

`skill.yaml` 格式：

```yaml
name: web_search
version: "1.0.0"
description: "搜索网页并返回结果"
type: tool                    # tool | code_exec | rag | composite
mode: builtin                 # builtin | external
module: tools                 # builtin: Python 模块名
tools: [search_web, fetch_page]  # builtin: 导出的工具函数
# external 模式:
# transport: stdio
# command: python
# args: ["server.py"]
required_permissions: [network]
```

### 3.3 registry.py — 技能注册中心

核心职责：

- `scan_and_register()` — 扫描 `skills/` 目录，解析 `skill.yaml`，写入 DB
- `enable(name)` — 调用 Loader 加载技能，标记 DB 为启用
- `disable(name)` — 卸载技能，标记 DB 为禁用
- `auto_enable_from_db()` — 启动时恢复之前的启用状态
- `get_enabled_tools()` — 收集所有启用的 builtin 工具函数
- `get_mcp_servers_config()` — 构建 external 技能的 MCP 配置

### 3.4 loader.py — 技能加载器

两种加载模式：

- **builtin**: 通过 `importlib` 动态加载 `tools.py`，收集指定的函数
- **external**: 构建子进程 MCP Server 配置（command + args + env）

### 3.5 engine.py — Agent 引擎

核心流程：

```
创建会话 → 接收 prompt → 构建 ClaudeCodeOptions → claude_query() → 流式返回事件
```

关键设计：
- 通过 `resume` + `continue_conversation` 实现多轮对话
- 将 SDK 的 `AssistantMessage`/`ResultMessage` 转换为统一的 SSE 事件
- 事件类型：`text`、`tool_use`、`tool_result`、`result`、`done`、`error`

### 3.6 session_store.py — 会话管理

- 基于 SQLite 持久化会话元信息和对话轮次
- 内存中跟踪活跃会话集合

---

## 4. REST API 设计

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/skills` | 列出所有技能 |
| `POST` | `/api/skills/scan` | 重新扫描技能目录 |
| `POST` | `/api/skills/{name}/enable` | 启用技能 |
| `POST` | `/api/skills/{name}/disable` | 禁用技能 |
| `POST` | `/api/sessions` | 创建 Agent 会话 |
| `GET` | `/api/sessions` | 列出所有会话 |
| `POST` | `/api/sessions/{id}/query` | 发送 prompt（SSE 流式响应） |
| `GET` | `/api/sessions/{id}/history` | 获取对话历史 |
| `DELETE` | `/api/sessions/{id}` | 关闭会话 |
| `GET` | `/api/audit` | 查询审计日志 |

### SSE 流式响应

`POST /api/sessions/{id}/query` 返回 Server-Sent Events：

```
event: text
data: {"text": "Hello..."}

event: tool_use
data: {"tool": "search_web", "tool_use_id": "...", "input": {...}}

event: tool_result
data: {"tool_use_id": "...", "content": "...", "is_error": false}

event: result
data: {"subtype": "...", "duration_ms": 1234, "session_id": "..."}

event: done
data: {}
```

---

## 5. 数据库设计

使用 SQLite (aiosqlite)，4 张表：

### skills 表

| 字段 | 类型 | 说明 |
|------|------|------|
| name | VARCHAR(128) PK | 技能名称 |
| version | VARCHAR(32) | 版本号 |
| description | TEXT | 描述 |
| skill_type | VARCHAR(32) | tool / code_exec / rag / composite |
| mode | VARCHAR(32) | builtin / external |
| enabled | BOOLEAN | 是否启用 |
| config_json | TEXT | 配置 JSON |
| registered_at | DATETIME | 注册时间 |

### sessions 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | VARCHAR(36) PK | UUID |
| system_prompt | TEXT | 系统提示词 |
| skills_json | TEXT | 关联技能列表 |
| max_turns | INTEGER | 最大轮次 |
| status | VARCHAR(16) | active / closed |
| created_at | DATETIME | 创建时间 |

### turns 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增 ID |
| session_id | VARCHAR(36) | 所属会话 |
| role | VARCHAR(16) | user / assistant |
| content | TEXT | 消息内容 |
| tool_calls_json | TEXT | 工具调用记录 |
| created_at | DATETIME | 创建时间 |

### audit_log 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增 ID |
| session_id | VARCHAR(36) | 所属会话 |
| event_type | VARCHAR(32) | 事件类型 |
| tool_name | VARCHAR(128) | 工具名称 |
| detail_json | TEXT | 事件详情 |
| blocked | BOOLEAN | 是否被拦截 |
| created_at | DATETIME | 创建时间 |

---

## 6. 安全架构

4 层纵深防御：

```
┌─────────────────────────────────────┐
│  Layer 1: API Bearer Token 认证     │  ← 入口鉴权
├─────────────────────────────────────┤
│  Layer 2: Skill 权限策略            │  ← 按技能类型限制可用工具
├─────────────────────────────────────┤
│  Layer 3: PreToolUse Hooks          │  ← Bash 命令拦截 + 路径限制
├─────────────────────────────────────┤
│  Layer 4: 全量审计日志              │  ← 所有工具调用记录到 DB
└─────────────────────────────────────┘
```

### Layer 1 — API 认证

- 通过 `AGENT_API_TOKEN` 环境变量配置
- 空值则禁用认证（开发模式）
- 使用 HTTP Bearer Token 方案

### Layer 2 — 权限策略

按技能类型限制可用的工具集：

| 技能类型 | 允许的工具 |
|----------|-----------|
| tool | 所有工具 |
| code_exec | Bash, computer, Read, Write, Edit |
| rag | Read, Grep, Glob, WebFetch, WebSearch |
| composite | 所有工具 |

### Layer 3 — Bash 命令沙箱

拦截的危险命令模式：
- `rm -rf /`, `rm -rf /*`
- `mkfs`, `dd if=`
- Fork 炸弹 `:(){:|:&};:`
- `chmod -R 777 /`
- 管道到 shell（`wget|sh`, `curl|sh`）
- `/dev/tcp/` 反弹 shell

### Layer 4 — 审计日志

所有工具调用自动记录到 `audit_log` 表，包含：
- 会话 ID、工具名称、调用参数
- 是否被拦截
- 时间戳

---

## 7. Web UI

基于 React + Vite + TailwindCSS 构建的 SPA，5 个页面：

| 页面 | 功能 |
|------|------|
| Dashboard | 状态概览、已启用技能、快捷操作 |
| Skills | 技能列表、启用/禁用开关、重新扫描 |
| Sessions | 创建/列表/关闭会话 |
| Conversation | SSE 流式对话、工具调用展示 |
| Audit | 可过滤的审计日志表格 |

构建产物 ~68KB (gzipped)，由 FastAPI 直接提供静态文件服务。

---

## 8. 依赖清单

| 包 | 用途 | 大小 |
|----|------|------|
| claude-code-sdk | Claude Agent SDK | ~58MB |
| fastapi | Web 框架 | ~1MB |
| uvicorn[standard] | ASGI 服务器 | ~2MB |
| sse-starlette | SSE 响应支持 | ~50KB |
| sqlalchemy | ORM | ~3MB |
| aiosqlite | SQLite 异步驱动 | ~50KB |
| greenlet | SQLAlchemy 异步支持 | ~200KB |
| pydantic-settings | 配置管理 | ~200KB |
| pyyaml | YAML 解析 | ~600KB |

**总计约 65MB**，对比 OpenClaw 的 1.4GB 减少 95%。
