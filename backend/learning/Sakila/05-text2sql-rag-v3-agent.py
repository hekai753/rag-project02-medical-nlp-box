# text2sql_query.py
import os
import logging
import yaml
import openai
import re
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

# 7. 执行 SQL 并返回结果
def execute_sql(sql: str):
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            cols = result.keys()
            rows = result.fetchall()
            return True, cols, rows
    except Exception as e:
        return False, None, str(e)

# 8. 生成 SQL 函数
def generate_sql(prompt: str, error_msg: str = None) -> str:
    if error_msg:
        prompt += f"\n之前的SQL执行失败，错误信息：{error_msg}\n请修正SQL语句："
    
    response = openai.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_sql = response.choices[0].message.content.strip()
    sql = extract_sql(raw_sql)
    logging.info(f"[生成] 原始输出: {raw_sql}")
    logging.info(f"[生成] 提取的SQL: {sql}")
    return sql

# 9. 核心流程：自然语言 -> SQL -> 执行 -> 返回
def text2sql(question: str, max_retries: int = 3):
    # 9.1 RAG 检索：DDL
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

    # 9.2 RAG 检索：示例对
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

    # 9.3 RAG 检索：字段描述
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

    # 9.4 组装基础 Prompt
    base_prompt = (
        f"### Schema Definitions:\n{ddl_context}\n"
        f"### Field Descriptions:\n{desc_context}\n"
        f"### Examples:\n{example_context}\n"
        f"### Query:\n\"{question}\"\n"
        "请只返回SQL语句，不要包含任何解释或说明。"
    )

    # 9.5 生成并执行 SQL，最多重试 max_retries 次
    error_msg = None
    for attempt in range(max_retries):
        logging.info(f"[执行] 第 {attempt + 1} 次尝试")
        
        # 生成 SQL
        sql = generate_sql(base_prompt, error_msg)
        
        # 执行 SQL
        success, cols, result = execute_sql(sql)
        
        if success:
            print("\n查询结果：")
            print("列名：", cols)
            for r in result:
                print(r)
            return
        
        error_msg = result
        logging.error(f"[执行] 第 {attempt + 1} 次执行失败: {error_msg}")
    
    print(f"执行失败，已达到最大重试次数 {max_retries}。")
    print("最后错误信息：", error_msg)

# 10. 程序入口
if __name__ == "__main__":
    user_q = input("请输入您的自然语言查询： ")
    text2sql(user_q)