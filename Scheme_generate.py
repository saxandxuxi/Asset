import os
import json
import asyncio
import aiohttp
from aiohttp import ClientSession, ClientTimeout
from typing import List, Dict, Any
from json_repair import loads
from prompt.Asset_Scheme_Prompt_Combined import get_combined_asset_scheme_prompt
from prompt.Asset_Scheme_Prompt3 import get_asset_Scheme_prompt3
from update_graph_dataset import process_unimported_asset
from utils.call_gpt import call_gpt_async
from utils.generate_asset_Node import generate_asset_basic_data
from utils.get_asset_name import get_asset_names
from utils.get_zones_info import get_zones_info
from utils.import_asset_data import Neo4jAssetManager
from utils.merge_assets_data import process_and_merge_assets
from utils.universal_rag_response import load_existing_knowledge_base, query_with_knowledge

CONCURRENT_LIMIT = 5  # 并发请求限制，可根据服务器承受能力调整
TIMEOUT = 300  # 超时时间（秒）
QWEN_API_KEY = os.environ.get('QWEN_API_KEY')
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

ZHIPU_API_KEY = os.environ.get('ZHIPU_API_KEY')
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/"


NEO4J_URI = "bolt://117.50.131.134:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"
async def generate_operate_context(system_prompt, user_query, rag_prompts, semaphore: asyncio.Semaphore) -> Dict[str, Any]:
    """处理单个未导入资产的异步任务"""
    async with semaphore:  # 控制并发量
        try:
            # 调用带超时的LLM接口
            answer, reasoning, usage = await asyncio.wait_for(
                query_with_knowledge(query=user_query,
                                     vector_store_path = "./chroma_db",
                                     system_prompt=system_prompt,
                                     rag_prompts=rag_prompts,
                                     embed_model = "./models/BAAI/bge-large-zh-v1___5",
                                     top_k=3,
                                     temperature=0.3,
                                     if_print=True),
                timeout=TIMEOUT
            )
            return {
                "answer": answer,
                "result": "success",
            }
        except Exception as e:
            print(f"处理未导入资产失败: {str(e)}")
            return {
                "result": "failed",
                "error": str(e)
            }


async def generate_operate_info(system_prompt, user_query, semaphore: asyncio.Semaphore,
                                api_key= ZHIPU_API_KEY,
                                base_url= ZHIPU_BASE_URL,
                                model='GLM-4.5') -> Dict[str, Any]:
    """处理单个未导入资产的异步任务"""
    async with semaphore:  # 控制并发量
        try:
            # 调用带超时的LLM接口
            answer, reasoning, usage = await call_gpt_async(prompt=user_query,
                                                            system_prompt=system_prompt,
                                                            temperature=0.3,
                                                            if_print=True,
                                                            api_key= api_key,
                                                            base_url= base_url,
                                                            model=model)
            return {
                "answer": answer,
                "result": "success",
            }
        except Exception as e:
            print(f"处理未导入资产失败: {str(e)}")
            return {
                "result": "failed",
                "error": str(e)
            }

async def main(assets):
    """
    处理资产信息并生成资产增益方案的主函数

    参数:
        assets: 资产列表，每个资产包含名称、地区，以及长度或面积
                格式示例: [{"asset_name":..., "asset_region":..., "asset_length":...},
                          {"asset_name":..., "asset_region":..., "asset_square":...}]
    """
    # 初始化Neo4j资产管理器（用于数据库交互）
    asset_manager = Neo4jAssetManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)

    # 第一部分：整理资产基础信息（检查/创建节点 + 合并数据）
    # 1. 区分已有资产节点和待导入资产（无节点的资产）
    existing_assets = []  # 数据库中已存在的资产节点信息
    unimported_assets = []  # 需要新建节点的资产

    for asset in assets:
        # 检查数据库中是否存在该资产节点
        asset_nodes = asset_manager.find_asset_node_by_name(asset_name=asset["asset_name"])

        if not asset_nodes:  # 不存在节点，准备生成新节点
            # 生成资产基础数据（含临时ID等）
            new_asset_data = generate_asset_basic_data(asset["asset_name"], asset_manager)
            unimported_assets.append(new_asset_data)
        else:  # 已存在节点，直接获取信息
            existing_assets.append(asset_nodes[0])

    # 2. 并发调用工作流创建新资产节点
    raw_new_assets = []
    semaphore = asyncio.Semaphore(CONCURRENT_LIMIT)# 控制并发量的信号量
    if unimported_assets:  # 仅当有待导入资产时执行
        process_tasks = [
            process_unimported_asset(asset, semaphore)
            for asset in unimported_assets
        ]

        # 等待所有处理任务完成
        raw_new_assets = await asyncio.gather(*process_tasks)

    new_assets = []
    for result in raw_new_assets:
        if result["result"] == "success":
            # 从原始数据中获取answer字符串
            asset_name = result["asset_name"]
            answer_str = result["answer"]
            try:
                answer_dict = json.loads(answer_str)
            except Exception as e:
                print(f"{asset_name}出错")
                # 使用json_repair修复JSON字符串
                repaired_data = loads(answer_str)  # 修复并解析为Python对象
                # 再次验证修复后的对象是否能正常序列化为JSON（确保修复有效）
                json.dumps(repaired_data)  # 若修复后仍有问题，会触发异常
                answer_dict = repaired_data
                print(f"{asset_name}数据修复成功，已加入列表")

            if all(key in answer_dict for key in ["asset_id", "operate_type", "asset_name"]):
                # 创建资产节点
                asset_manager.create_asset_node(
                    asset_id=answer_dict["asset_id"],
                    operate_type=answer_dict["operate_type"],
                    asset_name=answer_dict["asset_name"]
                )
            new_assets.append(answer_dict)

    # 合并已有资产和新创建资产的节点信息
    all_asset_nodes = existing_assets + new_assets
    # all_asset_nodes = existing_assets
    # 提取 all_asset_nodes 中的 asset_name 集合
    all_asset_nodes = [asset_node_info for asset_node_info in all_asset_nodes if asset_node_info["operate_type"] != ""]

    asset_names_in_nodes = {asset_node["asset_name"] for asset_node in all_asset_nodes}

    # 更新 assets 为 all_asset_nodes 中包含的资产信息
    assets = [asset for asset in assets if asset["asset_name"] in asset_names_in_nodes]

    # 过滤掉 operate_type 为空的资产节点

    # 3. 合并资产节点信息与输入的详细属性（地区、长度/面积）
    merged_assets = process_and_merge_assets(assets,all_asset_nodes)

    print("---------资产完整信息汇总-------------")
    for asset in merged_assets:
        print(asset)

    # 第二部分：生成资产增益方案
    # 1. 进行检索，检索后得到上下文
    # print("开始细化经营类型")
    # schemes_task1 = []
    # for asset_info in merged_assets:
    #     asset_name = asset_info["asset_name"]
    #     asset_id = asset_info["asset_id"]
    #     asset_operate_type = asset_info["operate_type"]
    #     asset_operate_type_list = asset_info["operate_type"].split(',')
    #     asset_region = asset_info["asset_region"]
    #     asset_square = asset_info["asset_square"]
    #     #生成提示词
    #     system_prompt,user_query = get_combined_asset_scheme_prompt(asset_name, asset_id, asset_region, asset_square, asset_operate_type)
    #     schemes_task1.append(generate_operate_context(
    #         system_prompt=system_prompt,
    #         user_query=user_query,
    #         rag_prompts=asset_operate_type_list,
    #         semaphore=semaphore
    #     ))
    # schemes_results1 = await asyncio.gather(*schemes_task1)
    # valid_schemes_results1  = [schemes_result1 for schemes_result1 in schemes_results1 if schemes_result1['result'] == "success"]
    # with open("schemes_results1.json", "w", encoding="utf-8") as f:
    #     json.dump(valid_schemes_results1, f, ensure_ascii=False, indent=2)

    with open("schemes_results1.json", "r", encoding="utf-8") as f:
        valid_schemes_results1 = json.load(f)

    print("开始组合经营类型")
    schemes_task3 = []
    #第三部分：组合经营类型，得到最终的schemes
    for schemes_result2 in valid_schemes_results1:
        step2_answer = schemes_result2['answer']  # 第一步得到的回答，然后将第一步得到的回答生成提示词
        system_prompt, user_query = get_asset_Scheme_prompt3(step2_answer)
        schemes_task3.append(generate_operate_info(system_prompt, user_query, semaphore))
    schemes_results3 = await asyncio.gather(*schemes_task3)
    raw_valid_schemes_results3 = [schemes_result3 for schemes_result3 in schemes_results3 if
                              schemes_result3['result'] == "success"]
    with open("raw_schemes_results3.json", "w", encoding="utf-8") as f:
        json.dump(raw_valid_schemes_results3, f, ensure_ascii=False, indent=2)

    valid_schemes_results3 = []
    for idx, schemes_result3 in enumerate(schemes_results3):
        if schemes_result3.get('result') != "success":
            continue

        answer = schemes_result3.get('answer')
        if not answer:
            print(f"第 {idx} 条数据：'answer' 字段为空，已跳过")
            continue

        try:
            # 先尝试直接解析原始JSON
            parsed_data = json.loads(answer)
            valid_schemes_results3.append(parsed_data)
            print(f"第 {idx} 条数据解析成功")

        except json.JSONDecodeError as e:
            print(f"\n第 {idx} 条数据原始JSON解析失败，尝试修复...")
            print(f"错误原因：{str(e)}")

            try:
                # 使用json_repair修复JSON字符串
                repaired_data = loads(answer)  # 修复并解析为Python对象
                # 再次验证修复后的对象是否能正常序列化为JSON（确保修复有效）
                json.dumps(repaired_data)  # 若修复后仍有问题，会触发异常
                valid_schemes_results3.append(repaired_data)
                print(f"第 {idx} 条数据修复成功，已加入列表")

            except Exception as repair_e:
                # 修复失败或修复后仍无法解析
                print(f"第 {idx} 条数据修复失败：{str(repair_e)}，已跳过")

        except Exception as e:
            print(f"\n第 {idx} 条数据处理发生未知错误：{str(e)}，已跳过")

    # 保存有效数据
    with open("schemes_results3.json", "w", encoding="utf-8") as f:
        json.dump(valid_schemes_results3, f, ensure_ascii=False, indent=2)



if __name__ == "__main__":
    # 示例资产列表（实际使用时可从文件读取）
    # assets = [
    #     {"asset_name": "下层广场", "asset_region": "浙江省宁波市余姚市凤山街道凤鸣云庐", "asset_square": 4377.238542061783}, # 线性资产（长度）
    #     {"asset_name": "休闲亭", "asset_region": "浙江省宁波市余姚市凤山街道宪卿第路凤鸣云庐", "asset_square": 18.32511006394075},
    #     {"asset_name": "山顶回廊", "asset_region": "浙江省宁波市余姚市凤山街道阳明东路凤鸣云庐", "asset_square": 527.923915552958},  # 块状资产（面积）
    # ]
    asset_names = get_asset_names("延安")
    asset_infos = []
    for asset_name in asset_names:
        try:
            asset_info = get_zones_info(asset_name)
            print(asset_info)
            asset_infos.append(asset_info)
        except Exception as e:
            print(f"{asset_name}出错，跳过")
    # 运行异步主函数
    asyncio.run(main(asset_infos))