import chromadb
from dotenv import load_dotenv
from utils.embedding_factory import EmbeddingFactory
from utils.embedding_config import EmbeddingProvider, EmbeddingConfig
import os
from typing import List, Dict
import logging
# 设置环境变量以解决protobuf问题
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

class StdService:
    """
    医学术语标准化服务
    使用向量数据库进行医学术语的标准化和相似度搜索
    """
    def __init__(self, 
                 provider="huggingface",
                 model="BAAI/bge-m3",
                 # db_path="db/snomed_bge_m3_chinese.db",
                 db_path="db/snomed_bge_m3_new.db",
                 # collection_name="concepts_with_chinese"):
                 collection_name="concepts_only_name"):
        """
        初始化标准化服务
        
        Args:
            provider: 嵌入模型提供商 (openai/bedrock/huggingface)
            model: 使用的模型名称
            db_path: ChromaDB 数据库路径
            collection_name: 集合名称
        """
        # 根据 provider 字符串匹配正确的枚举值
        provider_mapping = {
            'openai': EmbeddingProvider.OPENAI,
            'bedrock': EmbeddingProvider.BEDROCK,
            'huggingface': EmbeddingProvider.HUGGINGFACE
        }
        
        # 创建 embedding 函数
        embedding_provider = provider_mapping.get(provider.lower())
        if embedding_provider is None:
            raise ValueError(f"Unsupported provider: {provider}")
            
        config = EmbeddingConfig(
            provider=embedding_provider,
            model_name=model
        )
        self.embedding_func = EmbeddingFactory.create_embedding_function(config)
        
        # 连接 ChromaDB
        self.db_path = db_path
        self.collection_name = collection_name
        
        # 确保数据库目录存在
        os.makedirs(db_path, exist_ok=True)
        
        # 初始化客户端
        self.client = chromadb.PersistentClient(path=db_path)
        
        try:
            # 尝试获取集合
            self.collection = self.client.get_collection(name=collection_name)
            logger.info(f"Successfully connected to collection: {collection_name}")
        except Exception as e:
            logger.warning(f"Collection {collection_name} not found: {e}")
            logger.info(f"Collections available: {[c.name for c in self.client.list_collections()]}")
            raise ValueError(f"Collection {collection_name} not found in database")

    def search_similar_terms(self, query: str, limit: int = 5) -> List[Dict]:
        """
        搜索与查询文本相似的医学术语
        
        Args:
            query: 查询文本
            limit: 返回结果的最大数量
            
        Returns:
            包含相似术语信息的列表，每个术语包含：
            - concept_id: 概念ID
            - concept_name: 概念名称
            - domain_id: 领域ID
            - vocabulary_id: 词汇表ID
            - concept_class_id: 概念类别ID
            - standard_concept: 是否标准概念
            - concept_code: 概念代码
            - synonyms: 同义词
            - distance: 相似度距离
        """
        # 获取查询的向量表示
        query_embedding = self.embedding_func.embed_query(query)
        
        # 获取查询的向量表示
        query_embedding = self.embedding_func.embed_query(query)
        
        # 搜索相似项
        search_result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            include=["metadatas", "distances", "documents"]
        )

        results = []
        for i in range(len(search_result["ids"][0])):
            metadata = search_result["metadatas"][0][i]
            distance = search_result["distances"][0][i]

            logger.warning(f"metadata {metadata}")
            
            results.append({
                "concept_id": metadata.get("concept_id"),
                "concept_name": metadata.get("concept_name"),
                "domain_id": metadata.get("domain_id"),
                "vocabulary_id": metadata.get("vocabulary_id"),
                "concept_class_id": metadata.get("concept_class_id"),
                "standard_concept": metadata.get("standard_concept"),
                "concept_code": metadata.get("concept_code"),
                "synonyms": metadata.get("synonyms", ""),
                "chinese_translation": metadata.get("chinese_translation", ""),
                "distance": float(distance)
            })

        return results

    def __del__(self):
        """清理资源"""
        # ChromaDB 不需要显式释放资源，客户端会自动关闭
        pass