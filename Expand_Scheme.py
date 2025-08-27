import os
import json
import asyncio
from prompt.Select_Scheme_Prompt import select_scheme_prompt
from utils.call_gpt import call_gpt_async
from utils.get_asset_detail_pois import get_pois_info
from utils.zones_url_data import get_zones_url_data
from json_repair import loads
CONCURRENT_LIMIT = 5  # 并发请求限制，可根据服务器承受能力调整
QWEN_API_KEY = os.environ.get('QWEN_API_KEY')
QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

def extract_json_content(folder_path):
    result_str = ""
    # 遍历文件夹下的所有文件
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            # 筛选出以.json结尾的文件
            if file.endswith('.json'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        # 加载json文件内容
                        data = json.load(f)
                        # 将json内容转换为字符串并拼接
                        result_str += json.dumps(data, ensure_ascii=False) + "\n"
                except json.JSONDecodeError as e:
                    print(f"文件 {file_path} 解析错误: {e}")
                except Exception as e:
                    print(f"处理文件 {file_path} 时发生错误: {e}")
    return result_str



async def Expand_Scheme(asset_scheme_info, indicator_info, locations_info, semaphore: asyncio.Semaphore,
                        api_key= QWEN_API_KEY, base_url= QWEN_BASE_URL, model='qwen-flash') :
    system_prompt,user_query = select_scheme_prompt(asset_scheme_info, indicator_info, locations_info)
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

async def main():
    asset_scheme_dir = 'schemes_results3.json'
    with open(asset_scheme_dir, 'r', encoding='utf-8') as file:
        # 加载JSON内容并转换为字典
        asset_scheme_infos = json.load(file)
    indicator_dir = './data/延安指标库'
    indicator_info = extract_json_content(indicator_dir)
    semaphore = asyncio.Semaphore(CONCURRENT_LIMIT)
    Expand_task = []
    for asset_scheme_info in asset_scheme_infos:
        asset_name = asset_scheme_info['asset_name']
        raw_location_info = get_zones_url_data(asset_name)
        if raw_location_info ==[]:
            print(f"skip{asset_name}")
            continue
        locations_info = get_pois_info(raw_location_info, asset_name)
        if locations_info == {}:
            print(f"skip{asset_name}")
            continue
        Expand_task.append(Expand_Scheme(asset_scheme_info, indicator_info, locations_info, semaphore))
    schemes_expand_results = await asyncio.gather(*Expand_task)
    valid_schemes_expand_results = []
    for idx, schemes_expand_result in enumerate(schemes_expand_results):
        if schemes_expand_result["result"] == "success":
            answer = schemes_expand_result["answer"]
            try:
                # 先尝试直接解析原始JSON
                parsed_data = json.loads(answer)
                valid_schemes_expand_results.append(parsed_data)
                print(f"第 {idx} 条数据解析成功")

            except json.JSONDecodeError as e:
                print(f"\n第 {idx} 条数据原始JSON解析失败，尝试修复...")
                print(f"错误原因：{str(e)}")

                try:
                    # 使用json_repair修复JSON字符串
                    repaired_data = loads(answer)  # 修复并解析为Python对象
                    # 再次验证修复后的对象是否能正常序列化为JSON（确保修复有效）
                    json.dumps(repaired_data)  # 若修复后仍有问题，会触发异常
                    valid_schemes_expand_results.append(repaired_data)
                    print(f"第 {idx} 条数据修复成功，已加入列表")

                except Exception as repair_e:
                    # 修复失败或修复后仍无法解析
                    print(f"第 {idx} 条数据修复失败：{str(repair_e)}，已跳过")

            except Exception as e:
                print(f"\n第 {idx} 条数据处理发生未知错误：{str(e)}，已跳过")
    with open("expand_schemes_result.json", "w", encoding="utf-8") as f:
        json.dump(valid_schemes_expand_results, f, ensure_ascii=False, indent=2)

if __name__ == '__main__':
    indicator_dir = './data/延安指标库'
    indicator_info = extract_json_content(indicator_dir)
    print(indicator_info)
    asyncio.run(main())
