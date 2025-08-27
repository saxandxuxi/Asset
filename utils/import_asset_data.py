import json
from neo4j import GraphDatabase, exceptions


class Neo4jAssetManager:
    def __init__(self, uri, user, password):
        """初始化Neo4j连接驱动"""
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        """关闭数据库连接"""
        self.driver.close()

    def find_asset_node_by_id(self, asset_id):
        """
        查询是否存在指定asset_id的资产节点

        参数:
            asset_id: 要查询的资产ID

        返回:
            如果找到，返回节点属性字典；否则返回None
        """
        query = """
        MATCH (a:资产 {asset_id: $asset_id})
        RETURN a
        """

        with self.driver.session() as session:
            try:
                result = session.run(query, asset_id=asset_id)
                record = result.single()

                if record:
                    return record["a"].items()
                return None
            except exceptions.Neo4jError as e:
                print(f"查询资产节点时发生错误: {e}")
                return None

    def find_asset_node_by_name(self, asset_name):
        """
        根据asset_name查询资产节点

        参数:
            asset_name: 要查询的资产名称

        返回:
            如果找到，返回节点属性字典列表（可能有多个）；否则返回空列表
        """
        if not asset_name or not isinstance(asset_name, str):
            print("资产名称必须是非空字符串")
            return None

        query = """
        MATCH (a:资产 {asset_name: $asset_name})
        RETURN a
        """

        with self.driver.session() as session:
            try:
                result = session.run(query, asset_name=asset_name)
                # 收集所有匹配的节点
                nodes = []
                for record in result:
                    nodes.append(dict(record["a"].items()))
                return nodes
            except exceptions.Neo4jError as e:
                print(f"按名称查询资产节点时发生错误: {e}")
                return None

    def delete_asset_node_by_name(self, asset_name):
        """
        根据资产名称删除资产节点

        参数:
            asset_name: 要删除的资产名称

        返回:
            如果删除成功，返回True；否则返回False
        """
        if not asset_name or not isinstance(asset_name, str):
            print("资产名称必须是非空字符串")
            return False

        # 先检查节点是否存在
        existing_nodes = self.find_asset_node_by_name(asset_name)
        if not existing_nodes:
            print(f"未找到资产名称为 {asset_name} 的节点")
            return False

        # 删除节点的Cypher语句
        query = """
        MATCH (a:资产 {asset_name: $asset_name})
        DETACH DELETE a
        """

        with self.driver.session() as session:
            try:
                result = session.run(query, asset_name=asset_name)
                print(f"成功删除资产名称为 {asset_name} 的节点，删除了 {result.consume().counters.nodes_deleted} 个节点")
                return True
            except exceptions.Neo4jError as e:
                print(f"删除资产节点时发生错误: {e}")
                return False
    def create_asset_node(self, asset_id, operate_type, asset_name=None):
        """
        创建新的资产节点

        参数:
            asset_id: 资产ID
            operate_type: 运营类型，多个类型用逗号分隔
            asset_name: 资产名称（可选）
            asset_square: 资产面积（可选）

        返回:
            如果创建成功，返回节点属性字典；否则返回None
        """
        # 先检查节点是否已存在
        if self.find_asset_node_by_id(asset_id):
            print(f"资产节点 {asset_id} 已存在，无需创建")
            return None

        # 构建节点属性
        properties = {
            "asset_id": asset_id,
            "operate_type": operate_type,
            "asset_name": asset_name
        }


        # 创建节点的Cypher语句
        query = """
        CREATE (a:资产 $properties)
        RETURN a
        """

        with self.driver.session() as session:
            try:
                result = session.run(query, properties=properties)
                record = result.single()

                if record:
                    print(f"成功创建资产节点 {asset_id}")
                    return record["a"].items()
                return None
            except exceptions.Neo4jError as e:
                print(f"创建资产节点时发生错误: {e}")
                return None


def import_assets_from_json(asset_manager, json_file_path):
    """
    从JSON文件导入资产数据到Neo4j

    参数:
        asset_manager: Neo4jAssetManager实例
        json_file_path: JSON文件路径
    """
    try:
        # 读取JSON文件
        with open(json_file_path, 'r', encoding='utf-8') as f:
            assets_data = json.load(f)

        # 验证数据格式
        if not isinstance(assets_data, list):
            print("JSON文件格式错误，预期为列表类型")
            return

        # 遍历所有资产
        for asset in assets_data:
            # 检查必要字段
            if not all(key in asset for key in ['asset_id', 'operate_type']):
                print(f"跳过不完整的资产数据: {asset}")
                continue

            # 提取资产信息
            asset_id = asset['asset_id']
            operate_type = asset['operate_type']
            asset_name = asset.get('asset_name')


            # 创建资产节点
            asset_manager.create_asset_node(
                asset_id=asset_id,
                operate_type=operate_type,
                asset_name=asset_name
            )

        print("资产导入完成")

    except FileNotFoundError:
        print(f"错误: 找不到文件 {json_file_path}")
    except json.JSONDecodeError:
        print(f"错误: 无法解析JSON文件 {json_file_path}")
    except Exception as e:
        print(f"导入资产时发生错误: {e}")


# 示例用法
if __name__ == "__main__":
    # 配置Neo4j连接信息
    NEO4J_URI = "bolt://117.50.131.134:7687"
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = "12345678"

    # JSON文件路径
    JSON_FILE_PATH = "../data/Asset_Overlay_Plan.json"  # 替换为你的JSON文件路径

    # 初始化资产管理器
    asset_manager = Neo4jAssetManager(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)

    try:
        # 从JSON导入资产
        import_assets_from_json(asset_manager, JSON_FILE_PATH)
    finally:
        # 确保关闭连接
        asset_manager.close()
