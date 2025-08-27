import re


def build_retrieval_query(operate_type):
    # 从提示词里，用关键词匹配、正则，抽离核心需求
    core_needs = f"{operate_type}的全国收费/适合位置/投放位置/定价范围"
    return core_needs

if __name__ == "__main__":
    build_retrieval_query('公共厕所')
    print(build_retrieval_query('钓位'))