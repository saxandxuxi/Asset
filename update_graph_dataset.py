import os
import json
import asyncio
import aiohttp
from aiohttp import ClientSession, ClientTimeout
from typing import List, Dict, Any
from json_repair import loads
from prompt.Asset_Node_Prompt import get_asset_node_prompt
from utils.call_gpt import call_gpt_async
from utils.create_asset_id import create_asset_id
from utils.get_asset_name import get_asset_names
from utils.import_asset_data import Neo4jAssetManager
from utils.universal_rag_response import query_with_knowledge

# 配置参数
CONCURRENT_LIMIT = 3  # 并发请求限制
TIMEOUT = 300  # 超时时间（秒）
NEO4J_URI = "bolt://117.50.131.134:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

QWEN_API_KEY = os.environ.get('QWEN_API_KEY')
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

ZHIPU_API_KEY = os.environ.get('ZHIPU_API_KEY')
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/"

DOUBAO_API_KEY = 'accbe191-e8b5-48ce-958b-25cfa3d224a1'
DOUBAO_BASE_URL = 'https://ark.cn-beijing.volces.com/api/v3'

def check_and_prepare_asset(asset: str, asset_manager: Neo4jAssetManager) -> Dict[
                                                                                                                     str, Any] | None:
    asset_nodes = asset_manager.find_asset_node_by_name(asset_name=asset)

    if not asset_nodes:  # 未找到资产节点
        try:
            # 创建资产ID
            asset_id = create_asset_id(asset, asset_manager)
            print(f"为资产对象{asset}创建一个ID:{asset_id}")

            # 这里可以添加实际导入逻辑，如果导入失败则加入未导入列表
            # 暂时假设创建ID后未实际导入，全部加入未导入列表

            return {
                "asset_name": asset,
                "asset_id": asset_id
            }
            print(f"为资产 {asset} 创建ID: {asset_id}")
        except Exception as e:
            print(f"处理资产{asset}时出错: {str(e)}")
    else:
        return None

async def process_unimported_asset(asset: Dict[str, str],
                                   semaphore: asyncio.Semaphore,
                                   api_key= QWEN_API_KEY,
                                   base_url= QWEN_BASE_URL,
                                   model='qwen3-30b-a3b-thinking-2507') -> Dict[str, Any]:
    """处理单个未导入资产的异步任务"""
    async with semaphore:  # 控制并发量
        asset_name = asset["asset_name"]
        asset_id = asset["asset_id"]
        try:
            print(f"开始处理未导入资产: {asset_name} (ID: {asset_id})")
            system_prompt, user_query = get_asset_node_prompt(asset_name=asset_name, asset_id=asset_id)
            # 调用带超时的LLM接口
            answer, reasoning, usage = await call_gpt_async(prompt=user_query,
                                                            system_prompt=system_prompt,
                                                            temperature=0.1,
                                                            if_print=True,
                                                            api_key=api_key,
                                                            base_url=base_url,
                                                            model=model
                                                            )
            print(f"完成处理未导入资产: {asset_name}:{answer}")
            return {
                "asset_id": asset_id,
                "asset_name": asset_name,
                "answer": answer,
                "result": "success",
            }
        except Exception as e:
            print(f"处理未导入资产 {asset_name} 失败: {str(e)}")
            return {
                "asset_name": asset_name,
                "asset_id": asset_id,
                "result": "failed",
                "error": str(e)
            }



async def main(assets: List[str]):
    # 初始化资产管理器
    asset_manager = Neo4jAssetManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    total = len(assets)
    print(f"开始处理 {total} 个资产，并发数限制: {CONCURRENT_LIMIT}")

    # 存储未导入的资产信息
    unimport_asset_data: List[Dict[str, str]] = []

    try:
        # 1. 检查资产是否存在并准备数据
        for asset in assets:
            unimport_node_info = check_and_prepare_asset(asset,asset_manager)
            if unimport_node_info is not None:
                unimport_asset_data.append(unimport_node_info)

        print(f"资产检查完成，共{total}个资产，需导入{len(unimport_asset_data)}个")

        # 2. 并发处理未导入的资产
        if unimport_asset_data:
            process_semaphore = asyncio.Semaphore(CONCURRENT_LIMIT)
            process_tasks = [
                process_unimported_asset(asset, process_semaphore)
                for asset in unimport_asset_data
            ]

            # 等待所有处理任务完成
            process_results = await asyncio.gather(*process_tasks)

            # 处理结果统计
            success_count = sum(1 for res in process_results if res["result"] == "success")
            failed_count = len(process_results) - success_count
            print(f"未导入资产处理完成: 成功{success_count}个, 失败{failed_count}个")

            # 可以在这里添加结果保存逻辑，例如保存到文件
            with open("node_info_results.json", "w", encoding="utf-8") as f:
                json.dump(process_results, f, ensure_ascii=False, indent=2)

        #3.存入数据库
        for result in process_results:
            if result["result"] == "success":
                asset_name = result["asset_name"]
                # 从原始数据中获取answer字符串
                answer_str = result["answer"]
                # 将字符串解析为JSON字典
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
    except Exception as e:
        print(f"主流程出错: {str(e)}")
    finally:
        # 确保关闭数据库连接
        asset_manager.close()
        print("数据库连接已关闭")


if __name__ == "__main__":
    # 示例资产列表（实际使用时可从文件读取）
    # NewAssetNode_JSON_PATH = 'data/NewAssetNode.json'
    assets_list = get_asset_names("延安")
    # asset_manager = Neo4jAssetManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    # del_list = ["品牌餐饮"]
    # for asset_name in del_list:
    #     asset_manager.delete_asset_node_by_name(asset_name)
    # assets_list = ['山顶回廊','一号楼','二号楼','水','休闲亭','厕所','铺装','地下行人出入口','木甲板健身平台']
    # assets_list = ['厕所']
    # 运行异步主函数
    asyncio.run(main(assets_list))
