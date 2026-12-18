from datetime import datetime

# TraceEvent：记录 Agent 在某一步做了什么
class TraceEvent:
    def __init__(self, trace_id, stage, content):
        self.trace_id = trace_id    # 本次提问的编号
        self.stage = stage          # 当前阶段
        self.content = content      # 当前记录的内容
        # 创建事件时自动生成时间，不用手动传
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")