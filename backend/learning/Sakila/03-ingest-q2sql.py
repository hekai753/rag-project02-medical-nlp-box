# ingest_q2sql.py
import logging
import chromadb
import json
import os
import argparse

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 添加命令行参数解析
parser = argparse.ArgumentParser(description='将Q2SQL对导入ChromaDB')
parser.add_argument('--file', type=str, default="90-文档-Data/sakila/q2sql_pairs.json",
                    help='Q2SQL对文件路径')
parser.add_argument('--collection', type=str, default="q2sql_knowledge",
                    help='ChromaDB集合名称')
parser.add_argument('--db-path', type=str, default="backend/db/text2sql_milvus_sakila.db",
                    help='ChromaDB数据库路径')
args = parser.parse_args()

# 1. 加载 Q->SQL 对（假设 q2sql_pairs.json 数组，每项 { "question": ..., "sql": ... }）
with open(args.file, "r", encoding='utf-8') as f:
    pairs = json.load(f)
    logging.info(f"[Q2SQL] 从JSON文件加载了 {len(pairs)} 个问答对")

# 2. 连接 ChromaDB (创建或连接到本地数据库)
# 确保 db 目录存在
db_path = args.db_path
logging.info(f"[Q2SQL] 连接到ChromaDB，路径: {db_path}")
client = chromadb.PersistentClient(path=db_path)

# 3. 创建或获取集合
collection_name = args.collection
logging.info(f"[Q2SQL] 尝试获取或创建集合: {collection_name}")
try:
    # 尝试获取现有集合
    collection = client.get_collection(name=collection_name)
    logging.info(f"[Q2SQL] 集合 {collection_name} 已存在")
except Exception as e:
    logging.info(f"[Q2SQL] 集合不存在，创建新集合: {collection_name}")
    # 如果不存在则创建新集合
    collection = client.create_collection(
        name=collection_name
    )
    logging.info(f"[Q2SQL] 创建了新的集合 {collection_name}")

# 4. 准备数据
documents = []
ids = []
metadatas = []

logging.info(f"[Q2SQL] 准备处理 {len(pairs)} 个问答对")
for i, pair in enumerate(pairs):
    question = pair["question"]
    sql_text = pair["sql"]
    documents.append(question)
    ids.append(f"q2sql_{i}")  # 使用索引作为唯一ID
    metadatas.append({"question": question, "sql_text": sql_text})

logging.info(f"[Q2SQL] 准备处理 {len(documents)} 个问答对")

# 5. 批量插入数据到 ChromaDB
try:
    logging.info(f"[Q2SQL] 开始插入 {len(documents)} 条记录到ChromaDB")
    if len(documents) > 0:
        collection.add(
            documents=documents,
            ids=ids,
            metadatas=metadatas
        )
        logging.info(f"[Q2SQL] 成功插入了 {len(documents)} 条记录到ChromaDB")
    else:
        logging.warning(f"[Q2SQL] 没有文档需要插入")
except Exception as e:
    logging.error(f"[Q2SQL] 插入数据时出错: {e}")
    import traceback
    logging.error(f"[Q2SQL] 详细错误信息: {traceback.format_exc()}")

logging.info("[Q2SQL] 知识库构建完成")