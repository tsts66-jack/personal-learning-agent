# UPDATE：识别知识缺口，不自动改写知识库
def plan_knowledge_update(found_items):
    if not found_items:
        return "UPDATE：发现知识缺口，已加入待学习清单，后续人工补充"

    return "UPDATE：当前问题已有知识覆盖，暂不需要新增"