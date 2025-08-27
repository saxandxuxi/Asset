def process_and_merge_assets(assets_input, assets_neo):
    # 第一步：处理维度（保证length和square互斥）
    processed = []
    for asset in assets_input:
        has_length = 'asset_length' in asset and asset['asset_length'] is not None
        has_square = 'asset_square' in asset and asset['asset_square'] is not None
        # 复制并补全互斥属性
        item = asset.copy()
        item['asset_length'] = item.get('asset_length') if has_length else None
        item['asset_square'] = item.get('asset_square') if has_square else None
        processed.append(item)

    # 构建维度信息映射（asset_name -> 地区+维度）
    dim_map = {a['asset_name']: a for a in processed}

    # 第二步：合并（用列表推导式+字典解构快速拼接）
    merged = [
        {**a, **dim_map.get(a['asset_name'], {'asset_region': '未知地区', 'asset_length': None, 'asset_square': None})}
        for a in assets_neo
    ]

    # 补充仅在维度列表中的资产
    id_names = {a['asset_name'] for a in assets_neo}
    merged += [
        {**dim, 'asset_id': '无ID', 'operate_type': '无运营类型'}
        for dim in processed if dim['asset_name'] not in id_names
    ]

    return merged


# 示例用法
if __name__ == "__main__":
    assets_with_dimensions = [
        {"asset_name": "城市滨河绿道", "asset_region": "南京秦淮区", "asset_length": 5000},
        {"asset_name": "地下管廊", "asset_region": "上海浦东", "asset_square": 2000}
    ]

    assets_with_id = [
        {"asset_name": "城市滨河绿道", "asset_id": "101", "operate_type": "灯杆广告"},
        {"asset_name": "城际铁路绿地", "asset_id": "103", "operate_type": "生态农业"}
    ]

    for item in process_and_merge_assets(assets_with_dimensions, assets_with_id):
        print(item)


