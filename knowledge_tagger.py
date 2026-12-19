# 最小规则版知识点匹配，零依赖
# 后面做语义匹配时，只替换这个文件内部逻辑
KNOWLEDGE_RULES = {
    "RAG": ["rag", "检索增强", "检索增强生成"],
    "向量数据库": ["向量", "embedding", "嵌入", "向量库"],
    "MySQL行锁": ["行锁", "mysql", "数据库锁", "悲观锁"],
}


# 输入用户问题，返回命中的知识点名称列表
def tag_question(question):
    text = question.lower()
    matched = []

    for point_name, keywords in KNOWLEDGE_RULES.items():
        for keyword in keywords:
            if keyword.lower() in text:
                matched.append(point_name)
                break

    return matched