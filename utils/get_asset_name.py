import requests


def get_asset_names(project_name):
    """
    访问API获取指定项目的名称列表

    参数:
        project_name: 项目名称，如"玉皇山公园"

    返回:
        list: 包含名称的列表，如果发生错误则返回空列表
    """
    # API基础URL
    base_url = "http://192.168.11.101:8081/codes/names"

    try:
        # 发送GET请求
        response = requests.get(base_url, params={"project_name": project_name})

        # 检查请求是否成功
        response.raise_for_status()

        # 解析JSON响应
        data = response.json()

        # 返回names列表
        return data.get("names", [])

    except requests.exceptions.RequestException as e:
        print(f"请求发生错误: {e}")
        return []
    except ValueError as e:
        print(f"解析JSON失败: {e}")
        return []


# 使用示例
if __name__ == "__main__":
    project = "玉皇山公园"
    names = get_asset_names(project)
    print(f"获取到的名称列表: {names}")
    print(f"名称数量: {len(names)}")
