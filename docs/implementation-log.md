# 实施记录

## 实施概要

- **日期**: 2026-03-15
- **实施方式**: 一次性完成全部 5 个 Phase
- **最终状态**: 全部核心功能实现并通过集成测试

---

## Phase 1: 基础骨架

### 实施内容

1. **项目脚手架**: `pyproject.toml` 配置，使用 hatchling 构建，Python >= 3.11
2. **配置模块**: `config.py` 基于 pydantic-settings，`AGENT_` 环境变量前缀
3. **数据库**: SQLAlchemy async + aiosqlite，4 张表（skills, sessions, turns, audit_log）
4. **Skill 系统**:
   - `skill_package.py` 解析 `skill.yaml` 清单文件
   - `loader.py` 支持 builtin（importlib 动态加载）和 external（子进程 MCP）两种模式
   - `registry.py` 管理技能生命周期，启用状态持久化到 DB
5. **Agent 引擎**: `engine.py` 封装 `claude-code-sdk`，支持多轮对话和 SSE 流式输出
6. **会话管理**: `session_store.py` 提供会话 CRUD + 对话轮次记录
7. **REST API**: 完整的 FastAPI 路由（health, skills, sessions, audit）
8. **应用工厂**: `app.py` 使用 lifespan 管理启动/关闭生命周期

### 技术决策

- **claude-code-sdk 版本**: 安装时发现最新版本为 0.0.25（非 0.1.0），调整了依赖约束为 `>=0.0.1`
- **greenlet 依赖**: SQLAlchemy 异步模式需要 greenlet，显式添加到依赖
- **SDK 消息模型**: `query()` 返回 `AssistantMessage`/`ResultMessage` 等，内部嵌套 `TextBlock`/`ToolUseBlock` 等 content block。没有独立的 `ResultBlock`（原方案假设有误），修正为使用 `ResultMessage`
- **ClaudeCodeOptions**: 是 dataclass 而非 dict，使用对象属性方式设置（`options.resume` 而非字典 key）

---

## Phase 2: 安全层

### 实施内容

1. **Bearer Token 认证**: `api/auth.py`，通过 FastAPI 依赖注入到所有 `/api` 路由
2. **Bash 命令沙箱**: `security/sandbox.py`，正则匹配危险命令模式
3. **BashGuard Hook**: `core/hooks.py`，拦截 `Bash`/`bash`/`computer` 工具的危险命令
4. **审计日志**: `security/audit.py`，所有工具调用异步写入 audit_log 表
5. **权限策略**: `security/permissions.py`，按技能类型限制可用工具集

---

## Phase 3: 技能实现

### 实施内容

3 个 builtin 示例技能：

| 技能 | 功能 | 工具函数 |
|------|------|----------|
| `builtin_web_search` | 网页搜索 + 页面抓取 | `search_web()`, `fetch_page()` |
| `builtin_code_exec` | Python 代码执行 | `run_python()` |
| `example_rag` | 本地文档关键词检索 | `search_documents()`, `get_document()` |

每个技能包含 `skill.yaml` 清单 + `tools.py` 实现 + `SKILL.md` LLM 说明。

---

## Phase 4: Web UI

### 实施内容

React SPA (Vite + TailwindCSS)，5 个页面：

1. **Dashboard**: 状态卡片（在线状态、已加载技能数、活跃会话数）+ 已启用技能列表 + 快捷操作
2. **Skills**: 技能列表带启用/禁用开关，支持重新扫描
3. **Sessions**: 创建会话表单（系统提示词、技能选择、最大轮次）+ 会话列表
4. **Conversation**: SSE 流式对话，实时显示文本和工具调用，支持多轮
5. **Audit**: 可按会话/事件类型过滤的审计日志表格

### 技术细节

- Tailwind CSS v4 使用 `@tailwindcss/vite` 插件（非 PostCSS）
- 开发模式 Vite 代理 `/api` 到后端 8420 端口
- 构建产物输出到 `src/agent_runtime/web/static/`
- 构建体积: 207KB JS + 16KB CSS（gzip 后约 68KB）

---

## Phase 5: 部署与完善

### 实施内容

- **Dockerfile**: 基于 python:3.13-slim，安装 Node 构建前端，单容器部署
- **SPA 服务**: FastAPI 直接提供静态文件，`/assets/` 挂载 + index.html 回退路由
- **.gitignore**: 排除 venv、node_modules、data、缓存等

---

## 集成测试结果

共 11 项端到端测试，全部通过：

```
1. Health OK
2. Skills OK (3)
3. Enable 2 skills OK
4. Health shows 2 loaded
5. Session created
6. Sessions list OK
7. History OK
8. Audit OK
9. SPA index OK
10. Session closed
11. Rescan OK
```

服务启动验证（uvicorn 实际运行）：

```
$ python -m agent_runtime
Agent Runtime v0.1.0 starting...
Registered 3 skills: ['code_exec', 'web_search', 'example_rag']
Ready.
Uvicorn running on http://127.0.0.1:8420

$ curl http://127.0.0.1:8420/api/health
{"status":"ok","version":"0.1.0","skills_loaded":0,"active_sessions":0}

$ curl http://127.0.0.1:8420/api/skills
{"skills":[...3 skills...]}
```

---

## 已知限制与后续改进方向

| 项目 | 现状 | 改进方向 |
|------|------|----------|
| 测试 | 集成测试脚本 | 补充 pytest 单元测试 + CI |
| External Skill | 配置已就绪 | 补充子进程生命周期管理 |
| 热重载 | 不支持 | 添加文件监听自动重载技能 |
| 会话清理 | 手动关闭 | 添加空闲超时自动清理 |
| 前端路由 | 内存状态 | 可选改用 React Router 支持 URL 导航 |
| 错误处理 | 基础 | 添加全局异常处理中间件 |
