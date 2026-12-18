from datetime import datetime

from trace_event import TraceEvent
from db import init_db, save_event, save_session, list_events

print("个人学习溯源 Agent")
question = input("请输入你的问题：")

trace_id = datetime.now().strftime("t%Y%m%d%H%M%S")
now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

capture_event = TraceEvent(
    trace_id=trace_id,
    stage="CAPTURE",
    content=question
)

retrieve_event = TraceEvent(
    trace_id=trace_id,
    stage="RETRIEVE",
    content="尚未接入知识库，暂未检索到资料"
)

conn = init_db()
save_session(conn, trace_id, question, now)
save_event(conn, capture_event)
save_event(conn, retrieve_event)

print("\n本次溯源记录：")
for row in list_events(conn):
    print(row)

conn.close()