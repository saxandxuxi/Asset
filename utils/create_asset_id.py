def create_asset_id(asset_name, asset_manager):
    """
    根据资产名称创建4位以内（1-9999）的唯一资产ID，确保不与图数据库中已存在的ID重复

    参数:
        asset_name: 资产名称
        asset_manager: Neo4jAssetManager实例，用于检查ID是否存在

    返回:
        生成的4位以内唯一资产ID（整数）
    """
    if not asset_name or not isinstance(asset_name, str):
        raise ValueError("资产名称必须是非空字符串")

    # 基于资产名称生成一个1-9999的基础ID
    # 使用哈希值并取模确保在1-9999范围内
    name_hash = sum(ord(c) for c in asset_name)  # 简单的字符编码求和作为哈希基础
    base_id = (name_hash % 99999) + 1  # 确保结果在1-9999之间

    # 检查生成的ID是否已存在，如果存在则递增查找
    candidate_id = base_id
    max_id = 99999  # 最大4位数字
    attempts = 0

    while True:
        # 检查当前候选ID是否存在
        if not asset_manager.find_asset_node_by_id(str(candidate_id)):
            return candidate_id

        # 如果已存在，尝试下一个ID
        candidate_id += 1
        attempts += 1

        # 如果超过最大ID，则从1开始重新查找
        if candidate_id > max_id:
            candidate_id = 1

        # 防止无限循环（如果所有ID都被占用）
        if attempts > max_id:
            raise RuntimeError("数据库中已存在1-9999范围内的所有资产ID，无法生成新ID")