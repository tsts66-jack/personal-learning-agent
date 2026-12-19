# 离线模拟大模型，不发网络请求
def mock_chat(system_prompt, user_prompt):
    # 无资料时，严格按约束拒答
    if "本地检索资料：\n（无）" in user_prompt:
        return "没有可靠的本地检索资料，无法回答这个问题，不进行猜测。"

    # 有资料时，只做最简单的抽取式回答
    return "根据本地检索资料：相关内容见提供的资料条目，可据此回答。"