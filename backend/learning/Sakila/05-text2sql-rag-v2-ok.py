# text2sql_query.py
import os
import logging
import yaml
import re
from dotenv import load_dotenv
import chromadb
from chromadb.utils import embedding_functions
import torch
from sqlalchemy import create_engine, text
from openai import OpenAI

# 1. 环境与日志配置
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
load_dotenv()  # 加载 .env 环境变量

# 建议使用新 Response API 风格
# 例如: openai.chat.completions.create(...) 而非旧的 ChatCompletion.create

MODEL_NAME = os.getenv("OPENAI_MODEL", "o4-mini")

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

# 6. SQL 提取函数
def extract_sql(text: str) -> str:
    # 尝试匹配 SQL 代码块
    sql_blocks = re.findall(r'```sql\n(.*?)\n```', text, re.DOTALL)
    if sql_blocks:
        return sql_blocks[0].strip()
    
    # 如果没有找到代码块，尝试匹配 SELECT 语句
    select_match = re.search(r'SELECT.*?;', text, re.DOTALL)
    if select_match:
        return select_match.group(0).strip()
    
    # 如果都没有找到，返回原始文本
    return text.strip()

# 7. 核心流程：自然语言 -> SQL -> 执行 -> 返回
def text2sql(question: str):
    # 7.1 RAG 检索：DDL
    ddl_results = retrieve("ddl_knowledge", question, top_k=3)
    try:
        # 正确处理 ChromaDB 返回的结果结构
        ddl_context = ""
        if ddl_results and "metadatas" in ddl_results and ddl_results["metadatas"]:
            metadatas = ddl_results["metadatas"][0]  # 获取第一个查询的结果
            ddl_items = []
            for metadata in metadatas:
                if isinstance(metadata, dict):
                    ddl_text = metadata.get("ddl_text", "")
                    if ddl_text:
                        ddl_items.append(str(ddl_text))
            ddl_context = "\n".join(ddl_items)
    except Exception as e:
        logging.error(f"[检索] DDL处理错误: {e}")
        ddl_context = ""

    # 7.2 RAG 检索：示例对
    q2sql_results = retrieve("q2sql_knowledge_zh", question, top_k=3)
    try:
        # 正确处理 ChromaDB 返回的结果结构
        example_context = ""
        if q2sql_results and "metadatas" in q2sql_results and q2sql_results["metadatas"]:
            metadatas = q2sql_results["metadatas"][0]  # 获取第一个查询的结果
            example_items = []
            for metadata in metadatas:
                if isinstance(metadata, dict):
                    question_text = metadata.get("question", "")
                    sql_text = metadata.get("sql_text", "")
                    if question_text or sql_text:
                        example_items.append(f"NL: \"{question_text}\"\nSQL: \"{sql_text}\"")
            example_context = "\n".join(example_items)
    except Exception as e:
        logging.error(f"[检索] Q2SQL处理错误: {e}")
        example_context = ""

    # 7.3 RAG 检索：字段描述
    desc_results = retrieve("dbdesc_knowledge_zh", question, top_k=8)
    try:
        # 正确处理 ChromaDB 返回的结果结构
        desc_context = ""
        if desc_results and "metadatas" in desc_results and desc_results["metadatas"]:
            metadatas = desc_results["metadatas"][0]  # 获取第一个查询的结果
            desc_items = []
            for metadata in metadatas:
                if isinstance(metadata, dict):
                    table_name = metadata.get("table_name", "")
                    column_name = metadata.get("column_name", "")
                    description = metadata.get("description", "")
                    if table_name or column_name or description:
                        desc_items.append(f"{table_name}.{column_name}: {description}")
            desc_context = "\n".join(desc_items)
    except Exception as e:
        logging.error(f"[检索] 字段描述处理错误: {e}")
        desc_context = ""

    # 7.4 Prompt 组装
    prompt = (
        f"### Schema Definitions:\n{ddl_context}\n"
        f"### Field Descriptions:\n{desc_context}\n"
        f"### Examples:\n{example_context}\n"
        f"### Query:\n\"{question}\"\n"
        "请只返回SQL语句，不要包含任何解释或说明。"
    )
    logging.info("[生成] 开始生成SQL")
    api_key = os.getenv("DEEPSEEK_API_KEY")
    print(api_key)
    openai_client = OpenAI(
        base_url="https://api.deepseek.com",
        api_key=api_key
    )

    # 7.5 调用最新 Response API
    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    raw_sql = ""
    if response and response.choices and len(response.choices) > 0:
        choice = response.choices[0]
        if choice.message and choice.message.content:
            raw_sql = choice.message.content.strip()
    sql = extract_sql(raw_sql)
    logging.info(f"[生成] 原始输出: {raw_sql}")
    logging.info(f"[生成] 提取的SQL: {sql}")

    # 7.6 执行并打印结果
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

# 8. 程序入口
if __name__ == "__main__":
    user_q = input("请输入您的自然语言查询： ")
    text2sql(user_q)