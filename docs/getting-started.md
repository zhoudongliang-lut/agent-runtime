# Agent Runtime 快速开始

## 环境要求

- Python >= 3.11
- Node.js >= 18（仅前端构建需要）
- Claude CLI 已安装且认证完成

## 安装

### 方式一：本地开发

```bash
# 1. 克隆项目
cd agent-runtime

# 2. 创建虚拟环境并安装依赖
uv venv --python 3.13 .venv
source .venv/bin/activate
uv pip install -e .

# 3. 构建前端（可选，已有预构建产物）
cd web-ui
npm install
npm run build
cd ..

# 4. 启动
python -m agent_runtime
```

### 方式二：Docker

```bash
docker build -t agent-runtime .
docker run -p 8420:8420 agent-runtime
```

## 启动验证

服务启动后监听 `http://127.0.0.1:8420`。

```bash
# 健康检查
curl http://127.0.0.1:8420/api/health
# {"status":"ok","version":"0.1.0","skills_loaded":0,"active_sessions":0}

# 查看已注册技能
curl http://127.0.0.1:8420/api/skills
```

浏览器访问 `http://localhost:8420` 可看到 Web UI。

## 基本用法

### 1. 启用技能

```bash
curl -X POST http://127.0.0.1:8420/api/skills/web_search/enable
```

### 2. 创建会话

```bash
curl -X POST http://127.0.0.1:8420/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"system_prompt": "You are a helpful assistant.", "skills": ["web_search"], "max_turns": 10}'
```

响应返回 `session_id`。

### 3. 发送对话（SSE 流式）

```bash
curl -N -X POST http://127.0.0.1:8420/api/sessions/{session_id}/query \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is the weather today?"}'
```

### 4. 查看对话历史

```bash
curl http://127.0.0.1:8420/api/sessions/{session_id}/history
```

### 5. 关闭会话

```bash
curl -X DELETE http://127.0.0.1:8420/api/sessions/{session_id}
```

## 配置

通过环境变量配置，所有变量使用 `AGENT_` 前缀：

```bash
# 启用 API 认证
export AGENT_API_TOKEN="your-secret-token"

# 修改端口
export AGENT_PORT=9000

# 指定模型
export AGENT_MODEL="claude-sonnet-4-20250514"

# 自定义技能目录
export AGENT_SKILLS_DIR="/path/to/skills"

# 启动
python -m agent_runtime
```

启用认证后，所有 API 请求需携带 Bearer Token：

```bash
curl -H "Authorization: Bearer your-secret-token" http://127.0.0.1:8420/api/health
```

## 开发前端

```bash
cd web-ui
npm install
npm run dev    # 启动 Vite 开发服务器（自动代理 /api → 8420）
```

修改前端代码后，执行 `npm run build` 将产物输出到 `src/agent_runtime/web/static/`。
