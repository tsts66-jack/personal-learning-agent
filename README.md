# Personal Learning Agent & Knowledge Tracing System

一个带全链路溯源的个人学习助手骨架。核心不是直接调大模型，而是把提问、检索、回答、自检、知识缺口沉淀用同一个 trace_id 记录下来。

## 当前流程
CAPTURE → RETRIEVE → ANSWER → REFLECT → UPDATE

1. CAPTURE：记录用户问题
2. RETRIEVE：本地知识库关键词打分检索
3. ANSWER：基于检索结果生成模板回答
4. REFLECT：校验回答是否有检索来源，无来源不硬答
5. UPDATE：未命中的问题进入 pending_questions 待学习清单

## 技术栈
- Python
- SQLite
- Git
- VS Code

## 运行方式
python demo.py

## 数据表
- trace_events：全阶段溯源事件
- sessions：用户提问会话
- pending_questions：待学习问题清单

## 当前边界
- 检索是本地关键词打分，还不是向量检索
- 回答目前是模板生成，还没有接入大模型
- Knowledge Tracing 目前只有缺口记录，还没有掌握度和复习逻辑

## 后续计划
- 可插拔 LLM 生成模式
- 最小知识追踪：知识点关联、掌握状态、复习建议
- 简单测试与异常处理