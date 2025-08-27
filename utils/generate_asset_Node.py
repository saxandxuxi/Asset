
from utils.create_asset_id import create_asset_id

SYSTEM_REQUIRED_USER = "system_user"
CONCURRENT_LIMIT = 10  # 并发请求限制，可根据服务器承受能力调整
TIMEOUT = 300  # 超时时间（秒）

def generate_asset_basic_data(asset_name, asset_manager):
    try:
        # 创建资产ID
        asset_id = create_asset_id(asset_name, asset_manager)
        print(f"为资产对象{asset_name}创建一个ID:{asset_id}")

        # 这里可以添加实际导入逻辑，如果导入失败则加入未导入列表
        # 暂时假设创建ID后未实际导入，全部加入未导入列表
        asset_basic_data = {"asset_name": asset_name,
            "asset_id": asset_id}

        return asset_basic_data

    except Exception as e:
        print(f"处理资产{asset_name}时出错: {str(e)}")
