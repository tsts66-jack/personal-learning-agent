# Personal Learning Agent

一个带全链路 trace 的个人学习助手，当前为规则版最小可运行闭环。

## 已实现
- Session 管理与 trace 事件记录
- 用户问题捕获与知识点绑定
- 无证据问题进入 pending_questions
- 知识点提问次数统计
- LEARNING → REVIEWING 状态流转
- Dashboard 查看知识点和状态
- 本地关键词检索与打分
- 可插拔回答模块骨架

## 当前限制
- 尚未正式接入真实 LLM
- 当前检索不是完整向量检索 / Graph RAG
- 回答仍以规则模板为主

## 本地运行
```bash
python .\demo.py
python .\demo.py dashboard

## Roadmap
- [ ] BM25 检索
- [ ] 本地文档导入与切片
- [ ] 接入真实 LLM
- [ ] 向量检索 / Embedding
- [ ] 证据校验与有界反思循环
- [ ] LangGraph 流程编排
