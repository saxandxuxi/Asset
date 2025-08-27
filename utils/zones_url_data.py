import requests

from utils.get_asset_detail_pois import get_pois_info


def get_zones_url_data(asset_name):
    # API URL
    base_url = "http://192.168.11.101:8081/codes/zones"

    try:
        response = requests.get(base_url, params={"name": asset_name})

        # 检查请求是否成功
        response.raise_for_status()

        # 解析JSON响应
        data = response.json()
        return data
    except requests.exceptions.RequestException as e:
        print(f"请求发生错误: {e}")
        return []
    except ValueError as e:
        print(f"解析JSON失败: {e}")
        return []


if __name__ == "__main__":
    data = get_zones_url_data('休闲亭')
    pois = get_pois_info(data,'休闲亭')
    print(pois)