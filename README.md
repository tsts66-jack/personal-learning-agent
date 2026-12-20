# Personal Learning Agent

一个 local-first 的个人学习溯源 Agent。它把笔记、问题、勘误和拓展记录成带原文证据的长期记忆，并用可检查的检索与事件轨迹支持复习和回答。

## 闭环

`Capture → Trace → Query → Reflect → Update`

- **Capture**：采集概念、问题、勘误、拓展四类记忆，保留用户原文和标签。
- **Trace**：每次请求生成 trace ID，记录意图、策略、检索、推理、证据校验和记忆同步事件。
- **Query**：BM25 词法检索；可选 Chroma 向量召回；通过 RRF 融合，并按知识图谱邻居扩展最多 3 跳。可选 CrossEncoder 重排。
- **Reflect**：回看证据覆盖情况，证据不足时拒答并加入待学习问题。
- **Update**：同名内容冲突时先阻止覆盖；显式确认后创建新版本并保留勘误边和旧记录。

## 结构

```text
cli.py / demo.py
      │
      ▼
LangGraph Runtime ── Intent → Scope → Policy → Context → Retrieve → Verify
      │                                      │
      ├── SQLite (source of truth, revisions, traces, graph links)
      ├── ChromaDB (optional local vector index)
      ├── Redis (optional short-lived retrieval cache)
      └── OpenAI-compatible LLM (optional; local extractive fallback by default)
```

SQLite 是唯一事实源；Chroma、Redis 和模型服务均可选，缺席时核心流程仍可离线运行。LLM 只在已组装的本地证据范围内作答，回答需要引用有效记忆 ID，否则退回本地证据摘录。

## 安装

Python 3.11 或更新版本：

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

可选能力：

```powershell
python -m pip install -e ".[vector,redis,rerank]"
```

复制 `.env.example` 为 `.env` 后按需配置。密钥只从环境变量读取，不写入数据库或 Git。Chroma、Redis 和 CrossEncoder 默认关闭；启用 Redis 需要本机或远程 Redis 服务。

## 使用

```powershell
python demo.py capture "记录：RAG 先检索证据，再基于证据生成回答 #retrieval"
python demo.py ask "RAG 的核心流程是什么？"
python demo.py reflect "复盘 RAG"
python demo.py update "更正：RAG 需要引用检索证据"
python demo.py update "更正：RAG 需要引用检索证据" --approve-correction
python demo.py dashboard
python demo.py pending
python demo.py trace <trace-id>
```

`ask` 无证据时会说明无法可靠回答，并写入待学习问题。`update --approve-correction` 是明确的修订确认；普通 Capture 遇到冲突会拒绝覆盖。

## 配置

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `LEARNING_AGENT_DB` | `learning_agent.db` | SQLite 文件路径 |
| `ANSWER_MODE` | `local` | `local` 或 `llm` |
| `LLM_API_KEY` / `LLM_MODEL` | 空 | 兼容 OpenAI Chat Completions 的服务配置 |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | API 根地址 |
| `CHROMA_ENABLED` | `0` | 启用本地 Chroma 向量检索 |
| `CHROMA_PATH` | `./.chroma` | Chroma 持久化目录 |
| `REDIS_URL` | 空 | 例如 `redis://localhost:6379/0`；配置后缓存检索结果 60 秒 |
| `RERANKER_ENABLED` | `0` | 启用 CrossEncoder 重排 |
| `RERANKER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | CrossEncoder 模型名 |
| `MAX_RETRIEVALS` | `3` | 每次请求最多组装的证据条数 |
| `MAX_GRAPH_DEPTH` | `2` | 图扩展深度，硬上限 3 |

CLI 也可通过 `--max-tokens` 和 `--max-output-tokens` 覆盖单次请求预算。

## 测试与评估

```powershell
python -m pytest
python -m pytest --cov
```

评估集包含 260 个独立的中文概念检索 query，覆盖知识图谱、向量检索、Agent runtime、证据校验和记忆修订等主题；另有 SQLite、并发隔离、冲突保护、拒答和 trace 链路测试。

## 已知边界

- Chroma 默认 embedding 首次使用可能需要下载模型；本地 BM25 不依赖 Chroma。
- CrossEncoder 是可选重排器，模型首次运行需要下载权重；关闭时使用轻量词项重排。
- Redis 缓存可用 TTL 过期和记忆版本指纹避免长期陈旧；Redis 故障时退回本地检索。
- 当前笔记按一条记忆存储，尚无 PDF/Markdown 文件导入与自动 chunking。
- 评估用例覆盖检索和核心闭环，不代表已具备生产规模容量或临床/考试成绩预测能力。
