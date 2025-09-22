# ingest_dbdesc.py
import logging
import chromadb
import yaml
import os
import argparse

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 添加命令行参数解析
parser = argparse.ArgumentParser(description='将数据库描述导入ChromaDB')
parser.add_argument('--file', type=str, default="90-文档-Data/sakila/db_description.yaml",
                    help='数据库描述文件路径')
parser.add_argument('--collection', type=str, default="dbdesc_knowledge",
                    help='ChromaDB集合名称')
parser.add_argument('--db-path', type=str, default="backend/db/text2sql_milvus_sakila.db",
                    help='ChromaDB数据库路径')
args = parser.parse_args()

# 1. 加载 DB 描述（假设 db_description.yaml 格式为
#    table_name:
#       column_name: "业务含义"
#       ...
# )
with open(args.file, "r", encoding='utf-8') as f:
    desc_map = yaml.safe_load(f)
    logging.info(f"[DBDESC] 从YAML文件加载了 {len(desc_map)} 个表的描述")

# 2. 连接 ChromaDB (创建或连接到本地数据库)
# 确保 db 目录存在
db_path = args.db_path
logging.info(f"[DBDESC] 连接到ChromaDB，路径: {db_path}")
client = chromadb.PersistentClient(path=db_path)

# 3. 创建或获取集合
collection_name = args.collection
logging.info(f"[DBDESC] 尝试获取或创建集合: {collection_name}")
try:
    # 尝试获取现有集合
    collection = client.get_collection(name=collection_name)
    logging.info(f"[DBDESC] 集合 {collection_name} 已存在")
except Exception as e:
    logging.info(f"[DBDESC] 集合不存在，创建新集合: {collection_name}")
    # 如果不存在则创建新集合
    collection = client.create_collection(
        name=collection_name
    )
    logging.info(f"[DBDESC] 创建了新的集合 {collection_name}")

# 4. 准备数据
documents = []
ids = []
metadatas = []

count = 0
for tbl, cols in desc_map.items():
    for col, desc in cols.items():
        documents.append(desc)
        ids.append(f"{tbl}_{col}")  # 使用表名和列名组合作为唯一ID
        metadatas.append({"table_name": tbl, "column_name": col, "description": desc})
        count += 1

logging.info(f"[DBDESC] 准备处理 {len(documents)} 个字段描述")

# 5. 批量插入数据到 ChromaDB
try:
    logging.info(f"[DBDESC] 开始插入 {len(documents)} 条记录到ChromaDB")
    if len(documents) > 0:
        collection.add(
            documents=documents,
            ids=ids,
            metadatas=metadatas
        )
        logging.info(f"[DBDESC] 成功插入了 {len(documents)} 条记录到ChromaDB")
    else:
        logging.warning(f"[DBDESC] 没有文档需要插入")
except Exception as e:
    logging.error(f"[DBDESC] 插入数据时出错: {e}")
    import traceback
    logging.error(f"[DBDESC] 详细错误信息: {traceback.format_exc()}")

logging.info("[DBDESC] 知识库构建完成")