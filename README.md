# 知识溯源 · Personal Learning Agent

基于 Python 和 LangGraph 的个人学习知识管理系统，支持学习笔记存储、混合检索、知识关联、证据引用和版本追踪。

## 技术栈

- Python
- LangGraph
- SQLite
- Pydantic
- ChromaDB
- Redis
- Sentence Transformers
- DeepSeek API
- Pytest

## 核心功能

### 1. 长期记忆

支持四种知识类型

- Concept：概念
- Question：疑问
- Correction：勘误
- Extension：扩展

使用 SQLite 保存知识内容、来源及修订历史。

### 2. 混合检索

结合以下检索方法

- BM25 关键词检索
- ChromaDB 向量检索
- 知识图谱邻域扩展
- RRF 排名融合
- Cross-encoder 重排

### 3. Agent 工作流

使用 LangGraph 编排查询流程。

```mermaid
flowchart TD
    A[用户查询] --> B[输入校验]
    B --> C[意图分类]
    C --> D[策略编译]
    D --> E[检索路由]
    E --> F[混合检索与缓存]
    F --> G[证据结构检查]
    G --> H[上下文预算控制]
    H --> I[草稿回答]
    I --> J[引用编号校验]
```

### 4. 运行预算

支持以下限制

- 检索调用次数
- 图谱遍历深度
- 检索结果数量
- 回答字符长度
- 上下文估算 Token 数量

### 5. 缓存与溯源

使用 Redis 缓存查询结果，通过缓存版本号实现失效。

知识变更后可以触发缓存失效。

使用 SQLite 保存查询溯源记录和知识版本历史。

## 启动项目

### 安装依赖

在 Python 虚拟环境中执行

```powershell
python -m pip install langgraph pydantic chromadb redis sentence-transformers openai tiktoken pytest
```

### 启动 Redis

使用 WSL Ubuntu 时执行

```bash
sudo service redis-server start
redis-cli ping
```

预期返回 `PONG`。

### 配置 DeepSeek

在 PyCharm 的运行配置中设置环境变量

```text
DEEPSEEK_API_KEY
```

填写自己的 API Key。

未配置时可使用规则分类回退。

### 启动程序

```powershell
python main.py
```

菜单支持保存笔记、查询记忆、查看溯源、修订知识、建立关系及向量库同步。

首次使用向量检索前，在菜单中选择 8 同步记忆。

## 自动化测试

```powershell
python -m pytest -v
```

生成 JUnit 测试报告

```powershell
python -m pytest -v --junitxml=test-results/pytest.xml
```

## 检索评估

```powershell
python evaluate_retrieval.py
```

评估结果保存在 `eval_report.json`。

## 已有评估结果

基于当前 9 个查询的开发评估集

| 方法 | Recall@3 | MRR@3 |
|---|---:|---:|
| BM25 | 1.000 | 1.000 |
| Vector | 0.722 | 0.648 |
| Hybrid | 0.889 | 1.000 |

当前评估集规模较小，包含同主题改写。
上述结果用于验证评估流程，不能代表通用检索性能。

## 测试结果

最近一次全量运行有 43 个测试通过。

## 已知限制

- DeepSeek 用于意图分类，当前草稿回答主要通过证据模板生成。
- 引用校验检查编号是否来自本次证据，尚未验证语义一致性。
- Token 数使用 tiktoken 估算。
- 新增或修订记忆后需要同步 ChromaDB。
- 首次运行部分模型时需要下载模型文件。