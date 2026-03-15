# Skill 开发指南

## 概述

Skill 是 Agent Runtime 中可插拔的能力单元。每个 Skill 是 `skills/` 目录下的一个独立文件夹。

支持两种模式：
- **builtin**：Python 函数直接加载到主进程（低延迟，适合简单工具）
- **external**：独立进程的 MCP Server（隔离性好，适合第三方/不可信代码）

## 目录结构

```
skills/<skill_name>/
├── skill.yaml          # 必须：技能清单
├── SKILL.md            # 推荐：LLM 使用说明
├── tools.py            # builtin 模式：工具函数定义
├── server.py           # external 模式：MCP Server 入口
└── requirements.txt    # 可选：额外 Python 依赖
```

## skill.yaml 规范

### Builtin 模式

```yaml
name: my_tool              # 技能唯一标识
version: "1.0.0"           # 语义化版本
description: "工具描述"     # 展示用描述
type: tool                  # tool | code_exec | rag | composite
mode: builtin               # 加载模式
module: tools               # Python 模块文件名（不含 .py）
tools:                      # 导出的工具函数列表
  - function_a
  - function_b
required_permissions:       # 所需权限声明
  - network
```

### External 模式

```yaml
name: my_external_tool
version: "1.0.0"
description: "外部 MCP Server 工具"
type: tool
mode: external
transport: stdio            # stdio | http
command: python             # 启动命令
args: ["server.py"]         # 命令参数
env:                        # 环境变量
  API_KEY: "${MY_API_KEY}"
required_permissions:
  - network
```

## 编写 Builtin 工具函数

工具函数是普通的 Python 函数，函数签名即为工具参数：

```python
# tools.py
import json

def search_web(query: str, max_results: int = 5) -> str:
    """搜索网页并返回结果。

    Args:
        query: 搜索关键词。
        max_results: 最大返回结果数。

    Returns:
        JSON 格式的搜索结果。
    """
    # 实现搜索逻辑
    results = [{"title": "Example", "url": "https://example.com"}]
    return json.dumps(results, ensure_ascii=False)
```

要点：
- 函数必须返回 `str` 类型
- 使用 docstring 描述功能和参数（LLM 依赖此信息决策）
- 异常会被捕获并返回为错误信息

## 编写 SKILL.md

`SKILL.md` 的内容会被注入到 Agent 的 system prompt 中，帮助 LLM 理解如何使用此技能：

```markdown
# Web Search Skill

You have access to web search tools:

- `search_web(query, max_results=5)` — Search the web. Returns JSON array.
- `fetch_page(url)` — Fetch and extract text from a web page.

Use these tools when the user asks about current events or needs web information.
```

## 技能类型与权限

| 类型 | 用途 | 默认允许的工具 |
|------|------|----------------|
| `tool` | 通用工具 | 所有 |
| `code_exec` | 代码执行 | Bash, Read, Write, Edit |
| `rag` | 知识检索 | Read, Grep, Glob, WebFetch |
| `composite` | 组合技能 | 所有 |

## 注册与启用

1. 将技能文件夹放入 `skills/` 目录
2. 调用 `POST /api/skills/scan` 扫描注册
3. 调用 `POST /api/skills/{name}/enable` 启用

启用状态会持久化到数据库，重启后自动恢复。

## 现有示例

| 技能 | 类型 | 说明 |
|------|------|------|
| `builtin_web_search` | tool/builtin | DuckDuckGo 搜索 + 页面抓取 |
| `builtin_code_exec` | code_exec/builtin | Python 代码执行 |
| `example_rag` | rag/builtin | 本地文档关键词检索 |
