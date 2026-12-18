from datetime import datetime

from trace_event import TraceEvent
from db import (
    init_db,
    save_event,
    save_session,
    list_events,
    save_pending_question,
    list_pending_questions,
)
from knowledge import search_knowledge
from answer import build_answer
from reflect import reflect_on_answer
from update import plan_knowledge_update

print("个人学习溯源 Agent")
question = input("请输入你的问题：")

trace_id = datetime.now().strftime("t%Y%m%d%H%M%S")
now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# CAPTURE
capture_event = TraceEvent(
    trace_id=trace_id,
    stage="CAPTURE",
    content=question
)

# RETRIEVE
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

# ANSWER
answer_text = build_answer(question, found)

answer_event = TraceEvent(
    trace_id=trace_id,
    stage="ANSWER",
    content=answer_text
)

# REFLECT
reflect_content = reflect_on_answer(found, answer_text)

reflect_event = TraceEvent(
    trace_id=trace_id,
    stage="REFLECT",
    content=reflect_content
)

# UPDATE
update_content = plan_knowledge_update(found)

update_event = TraceEvent(
    trace_id=trace_id,
    stage="UPDATE",
    content=update_content
)

conn = init_db()
save_session(conn, trace_id, question, now)
save_event(conn, capture_event)
save_event(conn, retrieve_event)
save_event(conn, answer_event)
save_event(conn, reflect_event)
save_event(conn, update_event)

# 只有没命中时，才写入待学习清单
if not found:
    save_pending_question(
        conn=conn,
        trace_id=trace_id,
        question=question,
        reason="本地知识库无匹配内容"
    )

print("\n最终回答：")
print(answer_text)

print("\n反思检查：")
print(reflect_content)

print("\n更新计划：")
print(update_content)

print("\n本次溯源记录：")
for row in list_events(conn):
    print(row)

print("\n待学习清单：")
for row in list_pending_questions(conn):
    print(row)

conn.close()