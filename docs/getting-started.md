# Agent Runtime 快速开始

## 环境要求

- Python >= 3.11
- Node.js >= 18（仅前端构建需要）
- Claude CLI 已安装且认证完成（`claude --version` 验证）

## 安装

```bash
# 克隆项目
git clone https://github.com/zhoudongliang-lut/agent-runtime.git
cd agent-runtime

# 创建虚拟环境并安装依赖
uv venv --python 3.13 .venv
source .venv/bin/activate
uv pip install -e .

# 构建前端（可选，仓库已包含预构建产物）
cd web-ui && npm install && npm run build && cd ..
```

## 启动与停止

### 启动（前台运行）

```bash
cd agent-runtime
source .venv/bin/activate
python -m agent_runtime
```

服务监听 `http://127.0.0.1:8420`，按 `Ctrl+C` 停止。

### 启动（后台运行）

```bash
cd agent-runtime
source .venv/bin/activate
python -m agent_runtime > /tmp/agent-runtime.log 2>&1 &
echo $!  # 记住 PID
```

### 停止后台服务

```bash
pkill -f "python.*agent_runtime"
```

### 手机/外网访问（Cloudflare Tunnel）

如果需要从手机或其他设备访问：

```bash
# 安装（仅首次）
brew install cloudflared

# 启动隧道（服务需先启动）
cloudflared tunnel --url http://127.0.0.1:8420
```

终端会显示一个 `https://xxx.trycloudflare.com` 公网链接，手机浏览器直接打开即可。

停止隧道：

```bash
pkill -f "cloudflared tunnel"
```

### Docker 方式

```bash
docker build -t agent-runtime .
docker run -p 8420:8420 agent-runtime
```

## 启动验证

```bash
# 健康检查
curl http://127.0.0.1:8420/api/health
# {"status":"ok","version":"0.1.0","skills_loaded":0,"active_sessions":0}

# 查看已注册技能
curl http://127.0.0.1:8420/api/skills
```

浏览器访问 `http://localhost:8420` 可看到 Web UI。

## 基本用法

### 通过 Web UI（推荐）

1. 打开 `http://localhost:8420`
2. 进入 **技能** 页面，点击 **启用** 开启需要的技能
3. 进入 **会话** 页面，点击 **新建会话**，填写系统提示词、选择技能
4. 点击 **创建并打开**，开始对话

### 通过命令行

```bash
# 1. 启用技能
curl -X POST http://127.0.0.1:8420/api/skills/web_search/enable

# 2. 创建会话
curl -X POST http://127.0.0.1:8420/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"system_prompt": "You are a helpful assistant.", "skills": ["web_search"], "max_turns": 10}'
# 响应返回 session id

# 3. 发送对话（SSE 流式）
curl -N -X POST http://127.0.0.1:8420/api/sessions/{session_id}/query \
  -H "Content-Type: application/json" \
  -d '{"prompt": "搜索最近的 AI 新闻"}'

# 4. 查看对话历史
curl http://127.0.0.1:8420/api/sessions/{session_id}/history

# 5. 关闭会话
curl -X DELETE http://127.0.0.1:8420/api/sessions/{session_id}
```

## 配置

通过环境变量配置，所有变量使用 `AGENT_` 前缀：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `AGENT_HOST` | `127.0.0.1` | 监听地址 |
| `AGENT_PORT` | `8420` | 监听端口 |
| `AGENT_API_TOKEN` | `""` | API 认证 Token（空则禁用认证） |
| `AGENT_MODEL` | `claude-sonnet-4-20250514` | Claude 模型 |
| `AGENT_SKILLS_DIR` | `./skills` | 技能目录 |
| `AGENT_DATA_DIR` | `./data` | 数据目录 |
| `AGENT_DEFAULT_MAX_TURNS` | `30` | 默认最大对话轮次 |

示例：

```bash
# 启用认证 + 换端口
AGENT_API_TOKEN="my-secret" AGENT_PORT=9000 python -m agent_runtime
```

启用认证后，所有请求需携带 Bearer Token：

```bash
curl -H "Authorization: Bearer my-secret" http://127.0.0.1:9000/api/health
```

## 开发前端

```bash
cd web-ui
npm install
npm run dev    # Vite 开发服务器，自动代理 /api → 8420
```

修改后执行 `npm run build` 将产物输出到 `src/agent_runtime/web/static/`。
