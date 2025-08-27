import requests
def get_zones_info(asset_name):
    """
    访问API获取指定名称对应的zones信息，提取area、name和length字段

    参数:
        name: 要查询的名称，如"水"

    返回:
        list: 包含每个zone的area、name和length的字典列表，发生错误时返回空列表
    """
    # API URL
    base_url = "http://192.168.11.101:8081/codes/zones"

    try:
        response = requests.get(base_url, params={"name": asset_name})

        # 检查请求是否成功
        response.raise_for_status()

        # 解析JSON响应
        data = response.json()

        # 提取zones数组
        zones = data.get("zones", [])
        zone = zones[0]
        location = zone.get("location")
        region = location['display_name']

        if float(zone.get("area")) == 0 :
            zone_info = {
                    "asset_name": asset_name,
                    "asset_length": float(zone.get("length")),
                    "asset_region": region
                }
        else:
            zone_info = {
                    "asset_name": asset_name,
                    "asset_square": float(zone.get("area")),
                    "asset_region": region
                }


        return zone_info

    except requests.exceptions.RequestException as e:
        print(f"请求发生错误: {e}")
        return []
    except ValueError as e:
        print(f"解析JSON失败: {e}")
        return []


# 使用示例
if __name__ == "__main__":
    name = "南广场"
    zone_info = get_zones_info(name)
    print(f"获取到的{name}的区域信息:{zone_info}")
