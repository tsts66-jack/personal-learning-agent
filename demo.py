from datetime import datetime

from trace_event import TraceEvent
from db import init_db, save_event, save_session, list_events
from knowledge import search_knowledge

print("个人学习溯源 Agent")
question = input("请输入你的问题：")

trace_id = datetime.now().strftime("t%Y%m%d%H%M%S")
now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# 第一步：记录用户问题
capture_event = TraceEvent(
    trace_id=trace_id,
    stage="CAPTURE",
    content=question
)

# 第二步：查本地知识库
found = search_knowledge(question)

if found:
    # 把命中的知识标题拼起来，写进溯源记录
    titles = [item["title"] for item in found]
    retrieve_content = "命中知识：" + "、".join(titles)
else:
    retrieve_content = "没有命中本地知识库"

retrieve_event = TraceEvent(
    trace_id=trace_id,
    stage="RETRIEVE",
    content=retrieve_content
)

conn = init_db()
save_session(conn, trace_id, question, now)
save_event(conn, capture_event)
save_event(conn, retrieve_event)

print("\n本次溯源记录：")
for row in list_events(conn):
    print(row)

conn.close()