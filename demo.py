from trace_event import TraceEvent
from db import init_db, save_event, list_events

print("我开始跑了")

event = TraceEvent(
    trace_id="t001",
    stage="CAPTURE",
    content="我没懂什么是 RAG"
)

print("溯源事件已创建：")
print("编号：", event.trace_id)
print("阶段：", event.stage)
print("内容：", event.content)
print("时间：", event.timestamp)

# 写入 SQLite
conn = init_db()
save_event(conn, event)

print("\n数据库里现在有：")
for row in list_events(conn):
    print(row)

conn.close()