from datetime import datetime

from trace_event import TraceEvent
from db import init_db, save_event, save_session, list_events
from knowledge import search_knowledge
from answer import build_answer

print("个人学习溯源 Agent")
question = input("请输入你的问题：")

trace_id = datetime.now().strftime("t%Y%m%d%H%M%S")
now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# CAPTURE：记录用户问了什么
capture_event = TraceEvent(
    trace_id=trace_id,
    stage="CAPTURE",
    content=question
)

# RETRIEVE：查本地知识库
found = search_knowledge(question)

if found:
    titles = [item["title"] for item in found]
    retrieve_content = "命中知识：" + "、".join(titles)
else:
    retrieve_content = "没有命中本地知识库"

retrieve_event = TraceEvent(
    trace_id=trace_id,
    stage="RETRIEVE",
    content=retrieve_content
)

# ANSWER：根据检索结果生成回答
answer_text = build_answer(question, found)

answer_event = TraceEvent(
    trace_id=trace_id,
    stage="ANSWER",
    content=answer_text
)

conn = init_db()
save_session(conn, trace_id, question, now)
save_event(conn, capture_event)
save_event(conn, retrieve_event)
save_event(conn, answer_event)

print("\n最终回答：")
print(answer_text)

print("\n本次溯源记录：")
for row in list_events(conn):
    print(row)

conn.close()