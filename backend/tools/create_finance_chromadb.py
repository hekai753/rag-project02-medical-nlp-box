# 导入所需库
import chromadb  # 向量数据库
import pandas as pd  # 数据处理
from tqdm import tqdm  # 进度条显示
import logging  # 日志记录
from dotenv import load_dotenv  # 加载环境变量
load_dotenv()  # 加载.env文件中的环境变量
import torch  # PyTorch深度学习框架
from sentence_transformers import SentenceTransformer  # 句子嵌入模型
import os  # 操作系统相关功能

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 初始化嵌入模型
def get_embedding_model():
    """
    初始化并返回嵌入模型
    
    Returns:
        SentenceTransformer: 初始化后的嵌入模型
    """
    model_name = 'BAAI/bge-m3'  # 使用的嵌入模型名称
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'  # 选择设备（GPU或CPU）
    
    logging.info(f"加载嵌入模型 {model_name} 到 {device}")
    model = SentenceTransformer(model_name, device=device, trust_remote_code=True)
    return model

import argparse  # 命令行参数解析

# 解析命令行参数
parser = argparse.ArgumentParser(description='从金融CSV文件创建ChromaDB')
parser.add_argument('--file-path', type=str, default="data/万条金融标准术语.csv",
                    help='输入CSV文件路径')
parser.add_argument('--db-path', type=str, default="db/finance_bge_m3.db",
                    help='ChromaDB数据库存储路径')
parser.add_argument('--collection-name', type=str, default="finance_terms",
                    help='ChromaDB中的集合名称')
args = parser.parse_args()

# 使用提供的文件路径
file_path = args.file_path
db_path = args.db_path
collection_name = args.collection_name

# 确保数据库目录存在
os.makedirs(db_path, exist_ok=True)

# 初始化ChromaDB客户端
client = chromadb.PersistentClient(path=db_path)

# 检查集合是否存在，如果存在则删除
try:
    existing_collections = client.list_collections()
    for collection in existing_collections:
        if collection.name == collection_name:
            client.delete_collection(collection_name)
            logging.info(f"已删除现有集合: {collection_name}")
except Exception as e:
    logging.error(f"检查/删除集合时出错: {e}")

# 创建新集合
collection = client.create_collection(
    name=collection_name,
    metadata={"description": "金融标准术语"}
)
logging.info(f"已创建新集合: {collection_name}")

# 加载嵌入模型
embedding_model = get_embedding_model()

# 加载金融数据
logging.info("从CSV加载金融数据")
# 金融术语CSV文件没有表头，使用header=None
df = pd.read_csv(file_path, dtype=str, low_memory=False, header=None).fillna("NA")
# 重命名列
df.columns = ['term', 'category']

# 按批次处理数据，提高效率
batch_size = 1024  # 每批处理的记录数

# 使用tqdm显示处理进度
for start_idx in tqdm(range(0, len(df), batch_size), desc="处理批次"):
    end_idx = min(start_idx + batch_size, len(df))
    batch_df = df.iloc[start_idx:end_idx]
    logging.info(f"处理批次 {start_idx // batch_size + 1}/{(len(df) + batch_size - 1) // batch_size}，包含 {len(batch_df)} 条记录")
    
    # 准备文档、ID和元数据列表
    docs = []  # 存储文档文本
    ids = []   # 存储文档ID
    metadatas = []  # 存储文档元数据
    
    # 遍历批次中的每一行数据
    for idx, (_, row) in enumerate(batch_df.iterrows()):
        term = row['term']  # 金融术语
        category = row['category']  # 术语类别
        
        # 创建文档文本，这里直接使用术语作为文档内容
        doc_text = term
        docs.append(doc_text)
        
        # 创建唯一ID，格式为"finance_索引"
        doc_id = f"finance_{start_idx + idx}"
        ids.append(doc_id)
        
        # 创建元数据，包含术语和类别信息
        metadata = {
            "term": str(term),
            "category": str(category),
            "input_file": file_path
        }
        metadatas.append(metadata)
    
    # 生成文本嵌入向量
    try:
        # 使用嵌入模型将文档文本转换为向量表示
        embeddings = embedding_model.encode(docs, show_progress_bar=False).tolist()
        logging.info(f"已为批次 {start_idx // batch_size + 1} 生成嵌入向量")
    except Exception as e:
        logging.error(f"为批次 {start_idx // batch_size + 1} 生成嵌入向量时出错: {e}")
        continue
    
    # 将数据插入向量数据库
    try:
        collection.add(
            documents=docs,      # 文档文本
            embeddings=embeddings,  # 嵌入向量
            metadatas=metadatas,    # 元数据
            ids=ids             # 唯一ID
        )
        logging.info(f"已插入批次 {start_idx // batch_size + 1} 到数据库")
    except Exception as e:
        logging.error(f"插入批次 {start_idx // batch_size + 1} 到数据库时出错: {e}")

logging.info("数据插入过程已完成。")

# 示例查询
query = "A-Share"
logging.info(f"执行示例查询: '{query}'")

# 生成查询嵌入向量
query_embedding = embedding_model.encode(query).tolist()

# 使用嵌入向量进行搜索
search_result = collection.query(
    query_embeddings=[query_embedding],
    n_results=5,
    include=["documents", "metadatas", "distances"]
)
# 打印查询结果
logging.info(f"查询 '{query}' 的结果: {search_result}")