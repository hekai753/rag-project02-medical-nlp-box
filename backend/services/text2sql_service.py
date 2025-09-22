import os
import logging
import re
import chromadb
from sqlalchemy import create_engine, text
from openai import OpenAI
from typing import Dict, List, Any

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Text2SQLService:
    def __init__(self, db_path: str = "db/text2sql_milvus_sakila.db",
                 db_url: str = "mysql+pymysql://root:password@localhost:3306/sakila"):
        """
        初始化Text2SQL服务
        
        Args:
            db_path: ChromaDB数据库路径
            db_url: 目标数据库连接URL
        """
        self.client = chromadb.PersistentClient(path=db_path)
        self.engine = create_engine(db_url)
        self.model_name = os.getenv("OPENAI_MODEL", "o4-mini")
        
    def retrieve(self, collection_name: str, query_text: str, top_k: int = 3) -> Dict:
        """
        从ChromaDB中检索相关信息
        
        Args:
            collection_name: 集合名称
            query_text: 查询文本
            top_k: 返回结果数量
            
        Returns:
            检索结果字典
        """
        try:
            collection = self.client.get_collection(name=collection_name)
            results = collection.query(
                query_texts=[query_text],
                n_results=top_k
            )
            logger.info(f"[检索] {collection_name} 检索结果: {results}")
            return results
        except Exception as e:
            logger.error(f"[检索] {collection_name} 检索出错: {e}")
            return {"ids": [], "documents": [], "metadatas": []}
    
    def extract_sql(self, text: str) -> str:
        """
        从文本中提取SQL语句
        
        Args:
            text: 包含SQL的文本
            
        Returns:
            提取的SQL语句
        """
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
    
    def generate_sql_prompt(self, question: str) -> str:
        """
        生成SQL生成的Prompt
        
        Args:
            question: 自然语言问题
            
        Returns:
            构造的Prompt
        """
        # RAG 检索：DDL
        ddl_results = self.retrieve("ddl_knowledge", question, top_k=3)
        try:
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
            logger.error(f"[检索] DDL处理错误: {e}")
            ddl_context = ""

        # RAG 检索：示例对
        q2sql_results = self.retrieve("q2sql_knowledge_zh", question, top_k=3)
        try:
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
            logger.error(f"[检索] Q2SQL处理错误: {e}")
            example_context = ""

        # RAG 检索：字段描述
        desc_results = self.retrieve("dbdesc_knowledge_zh", question, top_k=8)
        try:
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
            logger.error(f"[检索] 字段描述处理错误: {e}")
            desc_context = ""

        # Prompt 组装
        prompt = (
            f"### Schema Definitions:\n{ddl_context}\n"
            f"### Field Descriptions:\n{desc_context}\n"
            f"### Examples:\n{example_context}\n"
            f"### Query:\n\"{question}\"\n"
            "请只返回SQL语句，不要包含任何解释或说明。"
        )
        
        return prompt
    
    def generate_sql(self, question: str) -> str:
        """
        将自然语言转换为SQL语句
        
        Args:
            question: 自然语言问题
            
        Returns:
            生成的SQL语句
        """
        prompt = self.generate_sql_prompt(question)
        logger.info("[生成] 开始生成SQL")
        
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            raise Exception("DEEPSEEK_API_KEY环境变量未设置")
            
        openai_client = OpenAI(
            base_url="https://api.deepseek.com",
            api_key=api_key
        )

        # 调用最新 Response API
        try:
            response = openai_client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0
            )
            raw_sql = ""
            if response and response.choices and len(response.choices) > 0:
                choice = response.choices[0]
                if choice.message and choice.message.content:
                    raw_sql = choice.message.content.strip()
            sql = self.extract_sql(raw_sql)
            logger.info(f"[生成] 原始输出: {raw_sql}")
            logger.info(f"[生成] 提取的SQL: {sql}")
            
            return sql
        except Exception as e:
            logger.error(f"[生成] SQL生成失败: {e}")
            raise Exception(f"SQL生成失败: {str(e)}")
    
    def execute_sql(self, sql: str) -> Dict[str, Any]:
        """
        执行SQL语句并返回结果
        
        Args:
            sql: 要执行的SQL语句
            
        Returns:
            执行结果，包括列名和行数据
        """
        try:
            # 安全检查：只允许SELECT语句
            if not sql.upper().strip().startswith("SELECT"):
                raise Exception("只允许执行SELECT语句")
                
            with self.engine.connect() as conn:
                result = conn.execute(text(sql))
                cols = result.keys()
                rows = result.fetchall()
                
                # 将结果转换为字典列表格式
                data = []
                for row in rows:
                    data.append(dict(zip(cols, row)))
                
                return {
                    "columns": list(cols),
                    "data": data,
                    "row_count": len(data)
                }
        except Exception as e:
            logger.error(f"[执行] 执行失败: {e}")
            raise Exception(f"SQL执行失败: {str(e)}")
    
    def evaluate_sql(self, question: str, generated_sql: str, expected_sql: str = None) -> Dict[str, Any]:
        """
        评估生成的SQL语句质量
        
        Args:
            question: 自然语言问题
            generated_sql: 生成的SQL语句
            expected_sql: 期望的SQL语句（如果有）
            
        Returns:
            评估结果字典
        """
        evaluation = {
            "question": question,
            "generated_sql": generated_sql,
            "expected_sql": expected_sql,
            "is_executable": False,
            "execution_result": None,
            "accuracy_score": 0.0 if expected_sql else None,
            "feedback": ""
        }
        
        # 检查SQL是否可执行
        try:
            execution_result = self.execute_sql(generated_sql)
            evaluation["is_executable"] = True
            evaluation["execution_result"] = execution_result
            evaluation["feedback"] = "SQL语句可成功执行"
        except Exception as e:
            evaluation["is_executable"] = False
            evaluation["feedback"] = f"SQL执行失败: {str(e)}"
            return evaluation
        
        # 如果提供了期望的SQL，计算准确度
        if expected_sql:
            # 简单的字符串匹配评估（实际应用中可以使用更复杂的评估方法）
            if generated_sql.lower().strip() == expected_sql.lower().strip():
                evaluation["accuracy_score"] = 1.0
                evaluation["feedback"] = "生成的SQL与期望SQL完全匹配"
            else:
                # 计算相似度（简化版）
                gen_words = set(generated_sql.lower().split())
                exp_words = set(expected_sql.lower().split())
                if len(exp_words) > 0:
                    similarity = len(gen_words.intersection(exp_words)) / len(exp_words)
                    evaluation["accuracy_score"] = round(similarity, 2)
                    evaluation["feedback"] = f"生成的SQL与期望SQL的词汇相似度为{similarity:.2%}"
                else:
                    evaluation["accuracy_score"] = 0.0
                    evaluation["feedback"] = "无法计算相似度"
        
        return evaluation
    
    def process(self, question: str, expected_sql: str = None) -> Dict[str, Any]:
        """
        处理自然语言到SQL的完整流程
        
        Args:
            question: 自然语言问题
            expected_sql: 期望的SQL语句（用于评估）
            
        Returns:
            处理结果字典
        """
        try:
            # 生成SQL
            generated_sql = self.generate_sql(question)
            
            # 评估SQL
            evaluation = self.evaluate_sql(question, generated_sql, expected_sql)
            
            return {
                "success": True,
                "question": question,
                "generated_sql": generated_sql,
                "evaluation": evaluation
            }
        except Exception as e:
            logger.error(f"处理自然语言到SQL时发生错误: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "question": question
            }