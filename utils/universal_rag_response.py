from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from utils.call_gpt import call_gpt_async
import asyncio
from itertools import chain
from prompt.rag_prompt import build_retrieval_query


def load_existing_knowledge_base(
        vector_store_path: str = "../chroma_db",
        embed_model: str = "../models/BAAI/bge-large-zh-v1___5"
) -> Chroma:
    """
    加载已构建的本地知识库

    :param vector_store_path: 向量库持久化路径
    :param embed_model: 嵌入模型名称（HuggingFace）
    :return: 加载好的 Chroma 向量库实例
    """
    # 初始化嵌入模型（需与构建知识库时使用的模型一致）
    embeddings = HuggingFaceEmbeddings(
        model_name=embed_model,
        model_kwargs={'device': 'cuda'}  # 保持与构建时一致
    )

    # 加载已存在的向量库
    db = Chroma(
        persist_directory=vector_store_path,
        embedding_function=embeddings
    )

    return db


def retrieve_relevant_docs(
        db: Chroma,
        query: str,
        top_k: int = 3
) -> list[str]:
    """
    从知识库中检索与查询相关的文档

    :param db: Chroma 向量库实例
    :param query: 用户查询
    :param top_k: 检索返回的最大文档数
    :return: 相关文档内容列表
    """
    if top_k <= 0:
        raise ValueError("top_k 必须为正整数")

    # 执行相似性检索
    results = db.similarity_search(query, k=top_k)

    # 提取文档内容
    relevant_docs = [doc.page_content for doc in results]

    return relevant_docs


def build_prompt_with_context(
        query: str,
        context_docs: list[str],
        system_prompt: str = "你是一个基于提供的知识库内容回答问题的助手。请严格根据以下提供的上下文信息回答问题，如果上下文信息不足，请明确说明。"
) -> tuple[str, str]:
    """
    构建包含上下文的完整提示词

    :param query: 用户查询
    :param context_docs: 检索到的相关文档
    :param system_prompt: 系统提示词
    :return: 系统提示词和用户提示词的元组
    """
    # 构建上下文部分
    context_str = "\n\n".join([f"相关文档 {i + 1}:\n{doc}" for i, doc in enumerate(context_docs)])

    # 构建用户提示词
    user_prompt = f"""基于以下上下文信息回答问题：

    上下文知识：{context_str}
    
    问题论述：{query}
    
    请根据上述上下文信息，用中文详细回答问题。如果上下文信息不足以回答，请明确说明。"""

    return system_prompt, user_prompt






async def query_with_knowledge(
        query: str,
        system_prompt: str,
        rag_prompts,
        db: Chroma = None,
        vector_store_path: str = "../chroma_db",
        embed_model: str = "../models/BAAI/bge-large-zh-v1___5",
        top_k: int = 3,
        temperature: float = 0,
        if_print: bool = False,
) -> tuple[str, str, any]:
    """
    结合知识库检索和大模型调用的完整查询流程

    :param query: 用户查询
    :param db: 已加载的Chroma实例（可选，若为None则自动加载）
    :param vector_store_path: 向量库路径
    :param embed_model: 嵌入模型路径
    :param top_k: 检索文档数量
    :param model: 大模型名称
    :param temperature: 生成温度
    :param if_print: 是否打印过程信息
    :return: 模型回答、推理过程和使用情况的元组
    """
    try:
        # 加载知识库（如果未提供）
        if db is None:
            db = load_existing_knowledge_base(vector_store_path, embed_model)

        relevant_docs = []
        # 检索相关文档
        for rag_prompt in rag_prompts:
            final_rag_prompt = build_retrieval_query(rag_prompt)
            relevant_doc = retrieve_relevant_docs(db, final_rag_prompt, top_k)
            relevant_docs.append(relevant_doc)

        relevant_docs = list(chain.from_iterable(relevant_docs))
        if if_print and relevant_docs:
            print(f"检索到 {len(relevant_docs)} 条相关文档：")
            for i, doc in enumerate(relevant_docs):
                print(f"\n文档 {i + 1}：{doc[:200]}...")  # 只显示前200字符

        # 构建带上下文的提示词
        system_prompt, user_prompt = build_prompt_with_context(query, relevant_docs,system_prompt)

        # 调用异步大模型接口
        content, reasoning, usage = await call_gpt_async(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            if_print=if_print
        )

        return content, reasoning, usage

    except Exception as e:
        print(f"查询过程中发生错误: {e}")
        return f"错误: {str(e)}", "查询过程出错", None


# 使用示例
if __name__ == "__main__":
    async def main():
        # 示例查询
        asset_name = "公共厕所"
        user_query = "请告诉厕所为资产对象的话，适合为此设置什么资产增益方案"
        # 调用带知识库的查询
        answer, reasoning, usage = await query_with_knowledge(
            query=user_query,
            system_prompt="你是一个基于提供的知识库内容回答问题的助手。请严格根据以下提供的上下文信息回答问题，如果上下文信息不足，请明确说明。",
            rag_prompts=['自动贩卖机','生活垃圾处理'],
            top_k=10,
            temperature=0.3,
            if_print=True
        )

        # 打印结果
        print("\n" + "=" * 50)
        print("最终回答:")
        print(answer)

        if usage:
            print(f"\nAPI 使用情况: 提示词 tokens: {usage.prompt_tokens}, "
                  f"回答 tokens: {usage.completion_tokens}, 总 tokens: {usage.total_tokens}")


    asyncio.run(main())
