# ingest_ddl.py
import logging
import yaml
import chromadb
import os

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# 1. 读取 DDL 列表（假设 ddl_statements.yaml 中存放 {table_name: "CREATE TABLE ..."}）
yaml_file_path = "90-文档-Data/sakila/ddl_statements.yaml"
logging.info(f"[DDL] 尝试从 {yaml_file_path} 加载DDL语句")

if not os.path.exists(yaml_file_path):
    logging.error(f"[DDL] 文件 {yaml_file_path} 不存在")
    exit(1)

with open(yaml_file_path,"r") as f:
    ddl_map = yaml.safe_load(f)
    logging.info(f"[DDL] 从YAML文件加载了 {len(ddl_map)} 个表/视图定义")

# 2. 连接 ChromaDB (创建或连接到本地数据库)
client = chromadb.PersistentClient(path="backend/db/text2sql_milvus_sakila.db")

# 3. 创建或获取集合
collection_name = "ddl_knowledge"
logging.info(f"[DDL] 尝试获取或创建集合: {collection_name}")
try:
    # 尝试获取现有集合
    collection = client.get_collection(name=collection_name)
    logging.info(f"[DDL] 集合 {collection_name} 已存在")
except Exception as e:
    logging.info(f"[DDL] 集合不存在，创建新集合: {collection_name}")
    # 如果不存在则创建新集合
    collection = client.create_collection(
        name=collection_name
    )
    logging.info(f"[DDL] 创建了新的集合 {collection_name}")

# 4. 准备数据
documents = []
ids = []
metadatas = []

logging.info(f"[DDL] 准备处理 {len(ddl_map)} 个表/视图的DDL语句")
for tbl, ddl in ddl_map.items():
    documents.append(ddl)
    ids.append(tbl)  # 使用表名作为唯一ID
    metadatas.append({"table_name": tbl, "ddl_text": ddl})

logging.info(f"[DDL] 准备处理 {len(documents)} 个表/视图的DDL语句")

# 5. 批量插入数据到 ChromaDB
try:
    logging.info(f"[DDL] 开始插入 {len(documents)} 条记录到ChromaDB")
    if len(documents) > 0:
        collection.add(
            documents=documents,
            ids=ids,
            metadatas=metadatas
        )
        logging.info(f"[DDL] 成功插入了 {len(documents)} 条记录到ChromaDB")
    else:
        logging.warning(f"[DDL] 没有文档需要插入")
except Exception as e:
    logging.error(f"[DDL] 插入数据时出错: {e}")
    import traceback
    logging.error(f"[DDL] 详细错误信息: {traceback.format_exc()}")

logging.info("[DDL] 知识库构建完成")

# 6. 验证插入结果
try:
    count = collection.count()
    logging.info(f"[DDL] 集合中当前文档数量: {count}")
    
    if count > 0:
        # 获取一些示例
        sample = collection.peek(limit=1)
        logging.info(f"[DDL] 示例文档 ID: {sample['ids'][0] if sample['ids'] else 'N/A'}")
except Exception as e:
    logging.error(f"[DDL] 验证数据时出错: {e}")