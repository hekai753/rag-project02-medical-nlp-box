# text2sql_query.py
import os
import logging
import yaml
import openai
from dotenv import load_dotenv
import chromadb
from chromadb.utils import embedding_functions
import torch
from sqlalchemy import create_engine, text

# 1. 环境与日志配置
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
load_dotenv()  # 加载 .env 环境变量

# 2. 初始化 OpenAI API（使用最新 Response API）
openai.api_key = os.getenv("OPENAI_API_KEY")

# 建议使用新 Response API 风格
# 例如: openai.chat.completions.create(...) 而非旧的 ChatCompletion.create

MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o")

# 3. 连接 ChromaDB
client = chromadb.PersistentClient(path="backend/db/text2sql_milvus_sakila.db")

# 4. 数据库连接（SAKILA）
DB_URL = os.getenv(
    "SAKILA_DB_URL", 
    "mysql+pymysql://root:password@localhost:3306/sakila"
)
engine = create_engine(DB_URL)

# 5. 检索函数
def retrieve(collection_name: str, query_text: str, top_k: int = 3):
    try:
        collection = client.get_collection(name=collection_name)
        results = collection.query(
            query_texts=[query_text],
            n_results=top_k
        )
        logging.info(f"[检索] {collection_name} 检索结果: {results}")
        return results
    except Exception as e:
        logging.error(f"[检索] {collection_name} 检索出错: {e}")
        return {"ids": [], "documents": [], "metadatas": []}

# 6. 核心流程：自然语言 -> SQL -> 执行 -> 返回
def text2sql(question: str):
    # 6.1 RAG 检索：DDL
    ddl_results = retrieve("ddl_knowledge", question, top_k=3)
    try:
        ddl_context = "\n".join(
            metadata.get("ddl_text", "") 
            for metadata in ddl_results.get("metadatas", [{}]) 
            if metadata
        ) if ddl_results.get("metadatas") else ""
    except Exception as e:
        logging.error(f"[检索] DDL处理错误: {e}")
        ddl_context = ""

    # 6.2 RAG 检索：示例对
    q2sql_results = retrieve("q2sql_knowledge", question, top_k=3)
    try:
        example_context = "\n".join(
            f"NL: \"{metadata.get('question', '')}\"\nSQL: \"{metadata.get('sql_text', '')}\"" 
            for metadata in q2sql_results.get("metadatas", [{}])
            if metadata
        ) if q2sql_results.get("metadatas") else ""
    except Exception as e:
        logging.error(f"[检索] Q2SQL处理错误: {e}")
        example_context = ""

    # 6.3 RAG 检索：字段描述
    desc_results = retrieve("dbdesc_knowledge", question, top_k=5)
    try:
        desc_context = "\n".join(
            f"{metadata.get('table_name', '')}.{metadata.get('column_name', '')}: {metadata.get('description', '')}"
            for metadata in desc_results.get("metadatas", [{}])
            if metadata
        ) if desc_results.get("metadatas") else ""
    except Exception as e:
        logging.error(f"[检索] 字段描述处理错误: {e}")
        desc_context = ""

    # 6.4 Prompt 组装
    prompt = (
        f"### Schema Definitions:\n{ddl_context}\n"
        f"### Field Descriptions:\n{desc_context}\n"
        f"### Examples:\n{example_context}\n"
        f"### Query:\n\"{question}\"\nSQL:"
    )
    logging.info("[生成] 开始生成SQL")

    # 6.5 调用最新 Response API
    response = openai.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    sql = response.choices[0].message.content.strip()
    logging.info(f"[生成] 生成的SQL: {sql}")

    # 6.6 执行并打印结果
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            cols = result.keys()
            rows = result.fetchall()
            print("\n查询结果：")
            print("列名：", cols)
            for r in rows:
                print(r)
    except Exception as e:
        logging.error(f"[执行] 执行失败: {e}")
        print("执行错误：", e)

# 7. 程序入口
if __name__ == "__main__":
    user_q = input("请输入您的自然语言查询： ")
    text2sql(user_q)