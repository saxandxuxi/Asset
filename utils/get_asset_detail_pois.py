import json


def get_pois_info(data,asset_name):
    """
    读取JSON文件并返回包含指定字段的字典列表

    参数:
        file_path (str): JSON文件的路径

    返回:
        list: 包含指定字段信息的字典列表，每个字典包含
              - outer_name: 最外层的name字段值
              - pois: 包含name、roadinters、roads字段的列表
    """
    try:
        result = None
        # 遍历所有zone
        for zone in data.get('zones', []):
            # 获取最外层的name字段
            outer_name = zone.get('name', '')
            if outer_name == asset_name:
                # 获取pois列表
                pois = []
                raw_response = zone.get('location', {}).get('raw_response', {})
                regeocode = raw_response.get('regeocode', {})

                # 提取pois中的name字段
                poi_list = regeocode.get('pois', [])
                # poi_names = [{"name": poi.get('name', '')} for poi in poi_list]

                # 提取roadinters和roads字段
                roadinters = regeocode.get('roadinters', [])
                roads = regeocode.get('roads', [])


                result = {
                    "asset_name": outer_name,
                    "pois": poi_list,
                    "roadinters": roadinters,
                    "roads": roads
                }
            else:
                continue

        return result

    except FileNotFoundError:
        print(f"错误：文件 '{file_path}' 不存在")
        return []
    except json.JSONDecodeError:
        print(f"错误：文件 '{file_path}' 不是有效的JSON格式")
        return []
    except Exception as e:
        print(f"处理文件时发生错误：{str(e)}")
        return []

if __name__ == '__main__':
    file_path = '../data/余姚POI分布_商业活跃度.json'
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    pois_info = get_pois_info(data,"休闲亭")
    for poi in pois_info:
        print(poi)