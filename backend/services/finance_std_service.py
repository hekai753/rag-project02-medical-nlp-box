import chromadb  # 导入ChromaDB向量数据库客户端
from dotenv import load_dotenv  # 加载环境变量
from utils.embedding_factory import EmbeddingFactory  # 嵌入模型工厂类
from utils.embedding_config import EmbeddingProvider, EmbeddingConfig  # 嵌入模型配置
import os  # 操作系统相关功能
from typing import List, Dict  # 类型注解
import logging  # 日志模块

# 设置环境变量以解决protobuf问题
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()
logger.info("环境变量已加载")

class FinanceStdService:
    """
    金融术语标准化服务类
    提供基于向量数据库的金融术语标准化和相似度搜索功能
    通过嵌入模型将文本转换为向量，然后在向量空间中查找相似的金融术语
    """
    def __init__(self, 
                 provider="huggingface",
                 model="BAAI/bge-m3",
                 db_path="db/finance_bge_m3.db",
                 collection_name="finance_terms"):
        """
        初始化金融标准化服务
        
        Args:
            provider: 嵌入模型提供商 (openai/bedrock/huggingface)
            model: 使用的模型名称
            db_path: ChromaDB 数据库路径
            collection_name: 集合名称
        """
        # 记录初始化参数
        logger.info(f"初始化金融标准化服务: 提供商={provider}, 模型={model}, 数据库路径={db_path}, 集合名称={collection_name}")

        # 根据 provider 字符串匹配正确的枚举值
        provider_mapping = {
            'openai': EmbeddingProvider.OPENAI,
            'bedrock': EmbeddingProvider.BEDROCK,
            'huggingface': EmbeddingProvider.HUGGINGFACE
        }
        
        # 创建 embedding 函数
        embedding_provider = provider_mapping.get(provider.lower())
        if embedding_provider is None:
            error_msg = f"不支持的提供商: {provider}，支持的提供商有: {list(provider_mapping.keys())}"
            logger.error(error_msg)
            raise ValueError(error_msg)
            
        config = EmbeddingConfig(
            provider=embedding_provider,
            model_name=model
        )
        logger.info(f"创建嵌入模型: {model}")
        self.embedding_func = EmbeddingFactory.create_embedding_function(config)
        
        # 连接 ChromaDB
        self.db_path = db_path
        self.collection_name = collection_name
        
        # 确保数据库目录存在
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        logger.info(f"确保数据库目录存在: {os.path.dirname(db_path)}")
        
        # 初始化客户端
        logger.info(f"连接到数据库: {db_path}")
        self.client = chromadb.PersistentClient(path=db_path)
        
        try:
            # 尝试获取集合
            self.collection = self.client.get_collection(name=collection_name)
            logger.info(f"成功连接到集合: {collection_name}")
        except Exception as e:
            logger.warning(f"未找到集合 {collection_name}: {str(e)}")
            logger.info(f"可用集合: {[c.name for c in self.client.list_collections()]}")
            error_msg = f"数据库中未找到集合 {collection_name}。请先运行 create_finance_chromadb.py 脚本创建集合。"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def search_similar_terms(self, query: str, limit: int = 5) -> List[Dict]:
        """
        搜索与查询文本相似的金融术语
        
        Args:
            query: 查询文本
            limit: 返回结果的最大数量
            
        Returns:
            包含相似术语信息的列表，每个术语包含：
            - term: 金融术语
            - category: 术语类别
            - distance: 相似度距离（值越小表示越相似）
        """
        logger.info(f"搜索相似金融术语: 查询='{query}', 返回数量={limit}")

        # 获取查询的向量表示
        logger.debug(f"为查询 '{query}' 生成嵌入向量")
        query_embedding = self.embedding_func.embed_query(query)
        
        # 搜索相似项
        logger.debug(f"在集合 '{self.collection_name}' 中搜索相似项")
        search_result = self.collection.query(
            query_embeddings=[query_embedding],  # 查询嵌入向量
            n_results=limit,  # 返回结果数量
            include=["metadatas", "distances", "documents"]  # 包含的信息
        )

        # 处理搜索结果
        results = []
        if search_result and "ids" in search_result and len(search_result["ids"]) > 0 and len(search_result["ids"][0]) > 0:
            logger.info(f"找到 {len(search_result['ids'][0])} 个相似术语")
            for i in range(len(search_result["ids"][0])):
                metadata = search_result["metadatas"][0][i]
                distance = search_result["distances"][0][i]

                result_item = {
                    "term": metadata.get("term"),
                    "category": metadata.get("category"),
                    "distance": float(distance)
                }
                results.append(result_item)
                logger.debug(f"相似术语 {i+1}: {result_item['term']} (类别: {result_item['category']}, 距离: {result_item['distance']})")
        else:
            logger.warning(f"未找到与 '{query}' 相似的金融术语")

        return results

    def __del__(self):
        """清理资源"""
        # ChromaDB 不需要显式释放资源，客户端会自动关闭
        logger.info("金融标准化服务已销毁，资源已释放")
        pass