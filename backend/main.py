from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from services.ner_service import NERService
from services.std_service import StdService
from services.abbr_service import AbbrService
from services.corr_service import CorrService
from services.gen_service import GenService
from services.finance_std_service import FinanceStdService
from services.finance_ner_service import FinanceNERService
from services.text2sql_service import Text2SQLService  # 添加这一行
from typing import List, Dict, Optional, Literal, Union, Any
from dotenv import load_dotenv
import os
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv()
# 创建 FastAPI 应用
app = FastAPI()

# 配置跨域资源共享
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],    
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化各个服务
ner_service = NERService()  # 命名实体识别服务
standardization_service = StdService()  # 医疗术语标准化服务
finance_standardization_service = FinanceStdService()  # 金融术语标准化服务
finance_ner_service = FinanceNERService()  # 金融命名实体识别服务
abbr_service = AbbrService()  # 缩写扩展服务
gen_service = GenService()  # 文本生成服务
corr_service = CorrService()  # 拼写纠正服务

logger.info("所有服务初始化完成，应用已准备就绪")

# 基础模型类
class BaseInputModel(BaseModel):
    """基础输入模型，包含所有模型共享的字段"""
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    llmOptions: Dict[str, str] = Field(
        default_factory=lambda: {
            "provider": "ollama",
            "model": "qwen2.5:7b"
        },
        description="大语言模型配置选项"
    )

class EmbeddingOptions(BaseModel):
    """向量数据库配置选项"""
    provider: Literal["huggingface", "openai", "bedrock"] = Field(
        default="huggingface",
        description="向量数据库提供商"
    )
    model: str = Field(
        default="BAAI/bge-m3",
        description="嵌入模型名称"
    )
    dbName: str = Field(
        default="snomed_bge_m3",
        description="向量数据库名称"
    )
    collectionName: str = Field(
        default="concepts_only_name",
        description="集合名称"
    )

class TextInput(BaseInputModel):
    """文本输入模型，用于标准化和命名实体识别"""
    text: str = Field(..., description="输入文本")
    options: Dict[str, bool] = Field(
        default_factory=dict,
        description="处理选项"
    )
    termTypes: Dict[str, bool] = Field(
        default_factory=dict,
        description="术语类型"
    )
    embeddingOptions: EmbeddingOptions = Field(
        default_factory=EmbeddingOptions,
        description="向量数据库配置选项"
    )

class AbbrInput(BaseInputModel):
    """缩写扩展输入模型"""
    text: str = Field(..., description="输入文本")
    context: str = Field(
        default="",
        description="上下文信息"
    )
    method: Literal["simple_ollama", "query_db_llm_rerank", "llm_rank_query_db"] = Field(
        default="simple_ollama",
        description="处理方法"
    )
    embeddingOptions: Optional[EmbeddingOptions] = Field(
        default_factory=EmbeddingOptions,
        description="向量数据库配置选项"
    )

class ErrorOptions(BaseModel):
    """错误生成选项"""
    probability: float = Field(
        default=0.3,
        description="错误生成概率",
        ge=0.0,
        le=1.0
    )
    maxErrors: int = Field(
        default=5,
        description="最大错误数量",
        ge=1
    )
    keyboard: Literal["qwerty", "azerty"] = Field(
        default="qwerty",
        description="键盘布局"
    )

class CorrInput(BaseInputModel):
    """拼写纠正输入模型"""
    text: str = Field(..., description="输入文本")
    method: Literal["correct_spelling", "add_mistakes"] = Field(
        default="correct_spelling",
        description="处理方法"
    )
    errorOptions: ErrorOptions = Field(
        default_factory=ErrorOptions,
        description="错误生成选项"
    )

class PatientInfo(BaseModel):
    """患者信息模型"""
    name: str = Field(..., description="患者姓名")
    age: Optional[int] = Field(
        None,
        description="患者年龄",
        ge=0
    )
    gender: Optional[Literal["M", "F", "O"]] = Field(
        None,
        description="患者性别"
    )
    medicalHistory: Optional[str] = Field(
        None,
        description="既往病史"
    )

class GenInput(BaseInputModel):
    """医疗内容生成输入模型"""
    patient_info: PatientInfo = Field(..., description="患者信息")
    symptoms: List[str] = Field(..., description="症状列表")
    diagnosis: str = Field(
        default="",
        description="诊断结果"
    )
    treatment: str = Field(
        default="",
        description="治疗方案"
    )
    method: Literal["generate_medical_note", "generate_differential_diagnosis", "generate_treatment_plan"] = Field(
        default="generate_medical_note",
        description="生成方法"
    )

# 添加Text2SQL输入模型
class Text2SQLInput(BaseModel):
    """Text2SQL输入模型"""
    question: str = Field(..., description="自然语言问题")
    expected_sql: Optional[str] = Field(None, description="期望的SQL语句（用于评估）")
    db_config: Optional[Dict[str, str]] = Field(None, description="数据库配置")

# 初始化Text2SQL服务
DB_URL = os.getenv(
    "SAKILA_DB_URL",
    "mysql+pymysql://root:password@localhost:3306/sakila"
)
text2sql_service = Text2SQLService(db_url=DB_URL)

# API 端点：金融命名实体识别
@app.post("/api/ner/finance")
async def finance_ner(input: TextInput):
    """
    金融术语命名实体识别API端点
    识别输入金融文本中的命名实体
    
    Args:
        input: TextInput - 包含输入文本和配置选项的请求体
    
    Returns:
        dict: 包含命名实体识别结果的响应
    
    Raises:
        HTTPException: 处理过程中发生错误时抛出
    """
    try:
        # 记录请求信息
        logger.info(f"收到金融命名实体识别请求: 文本='{input.text}', 选项={input.options}")

        # 配置术语类型
        term_types = []
        if input.termTypes:
            term_types = [k for k, v in input.termTypes.items() if v]
        logger.debug(f"术语类型配置: {term_types}")

        # 进行金融命名实体识别
        logger.info(f"开始金融命名实体识别")
        ner_results = finance_ner_service.process(input.text, input.options, term_types)
        logger.info(f"金融命名实体识别完成")

        # 返回结果
        return {
            "success": True,
            "data": ner_results,
            "message": "金融命名实体识别成功"
        }
    except Exception as e:
        logger.error(f"金融命名实体识别失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"金融命名实体识别失败: {str(e)}")

# API 端点：医疗术语标准化
@app.post("/api/std/medical")
async def medical_standardization(input: TextInput):
    """
    医疗术语标准化API端点
    将输入的医疗文本中的术语标准化为标准医疗术语
    
    Args:
        input: TextInput - 包含输入文本和配置选项的请求体
    
    Returns:
        dict: 包含标准化结果的响应
    
    Raises:
        HTTPException: 处理过程中发生错误时抛出
    """
    try:
        # 记录请求信息
        logger.info(f"收到医疗术语标准化请求: 文本='{input.text}', 选项={input.options}, 嵌入配置={input.embeddingOptions}")

        # 配置术语类型
        all_medical_terms = input.options.pop('allMedicalTerms', False)
        term_types = {'allMedicalTerms': all_medical_terms}
        logger.debug(f"术语类型配置: {term_types}")

        # 进行命名实体识别
        logger.info(f"开始命名实体识别")
        ner_results = ner_service.process(input.text, input.options, term_types)
        logger.info(f"命名实体识别完成")

        # 初始化标准化服务
        logger.info(f"初始化医疗标准化服务: 提供商={input.embeddingOptions.provider}, 模型={input.embeddingOptions.model}")
        standardization_service = StdService(
            provider=input.embeddingOptions.provider,
            model=input.embeddingOptions.model,
            db_path=f"db/{input.embeddingOptions.dbName}.db",
            collection_name=input.embeddingOptions.collectionName
        )

        # 获取识别到的实体
        entities = ner_results.get('entities', [])
        if not entities:
            logger.warning(f"未识别到任何医疗术语")
            return {"message": "未识别到任何医疗术语", "standardized_terms": []}

        # 标准化每个实体
        logger.info(f"开始标准化 {len(entities)} 个识别到的实体")
        standardized_results = []
        for entity in entities:
            std_result = standardization_service.search_similar_terms(entity['word'])
            standardized_results.append({
                "original_term": entity['word'],
                "entity_group": entity['entity_group'],
                "standardized_results": std_result
            })
            logger.debug(f"标准化实体 '{entity['word']}' 完成")

        logger.info(f"医疗术语标准化完成，共处理 {len(entities)} 个术语")
        return {
            "message": "医疗术语标准化成功完成",
            "original_text": input.text,
            "standardized_terms": standardized_results
        }
    except Exception as e:
        error_msg = f"医疗术语标准化过程中发生错误: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

# API 端点：金融术语标准化
@app.post("/api/std/finance")
async def finance_standardization(input: TextInput):
    """
    金融术语标准化API端点
    将输入的金融文本中的术语标准化为标准金融术语
    
    Args:
        input: TextInput - 包含输入文本和配置选项的请求体
            input.text: 要标准化的金融文本
            input.embeddingOptions: 向量数据库配置选项
                provider: 嵌入模型提供商 (huggingface/openai/bedrock)
                model: 嵌入模型名称
                dbName: 向量数据库名称
                collectionName: 集合名称
    
    Returns:
        dict: 包含标准化结果的响应
            message: 处理状态消息
            original_text: 原始输入文本
            standardized_terms: 标准化后的术语列表，每个术语包含:
                term: 标准金融术语
                category: 术语类别
                distance: 相似度距离（值越小表示越相似）
    
    Raises:
        HTTPException: 处理过程中发生错误时抛出
    """
    try:
        # 记录请求信息
        logger.info(f"收到金融术语标准化请求: 文本='{input.text}', 嵌入配置={input.embeddingOptions}")

        # 初始化金融标准化服务
        logger.info(f"初始化金融标准化服务: 提供商={input.embeddingOptions.provider}, 模型={input.embeddingOptions.model}")
        finance_std_service = FinanceStdService(
            provider=input.embeddingOptions.provider,
            model=input.embeddingOptions.model,
            db_path=f"db/{input.embeddingOptions.dbName}.db",
            collection_name=input.embeddingOptions.collectionName
        )

        # 标准化输入文本
        logger.info(f"开始标准化金融术语: '{input.text}'")
        std_result = finance_std_service.search_similar_terms(input.text)
        logger.info(f"金融术语标准化完成，找到 {len(std_result)} 个相似术语")

        return {
            "message": "金融术语标准化成功完成",
            "original_text": input.text,
            "standardized_terms": std_result
        }
    except Exception as e:
        error_msg = f"金融术语标准化过程中发生错误: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

# API 端点：术语标准化（兼容旧版）
@app.post("/api/std")
async def standardization(input: TextInput):
    """
    术语标准化API端点（兼容旧版）
    此端点为兼容旧版请求保留，默认处理医疗术语标准化
    
    Args:
        input: TextInput - 包含输入文本和配置选项的请求体
    
    Returns:
        dict: 包含标准化结果的响应
    
    Raises:
        HTTPException: 处理过程中发生错误时抛出
    """
    try:
        # 记录请求信息
        logger.info(f"收到术语标准化请求（兼容旧版）: 文本='{input.text}', 选项={input.options}, 嵌入配置={input.embeddingOptions}")

        # 配置术语类型
        all_medical_terms = input.options.pop('allMedicalTerms', False)
        term_types = {'allMedicalTerms': all_medical_terms}
        logger.debug(f"术语类型配置: {term_types}")

        # 进行命名实体识别
        logger.info(f"开始命名实体识别")
        ner_results = ner_service.process(input.text, input.options, term_types)
        logger.info(f"命名实体识别完成")

        # 初始化标准化服务
        logger.info(f"初始化医疗标准化服务: 提供商={input.embeddingOptions.provider}, 模型={input.embeddingOptions.model}")
        standardization_service = StdService(
            provider=input.embeddingOptions.provider,
            model=input.embeddingOptions.model,
            db_path=f"db/{input.embeddingOptions.dbName}.db",
            collection_name=input.embeddingOptions.collectionName
        )

        # 获取识别到的实体
        entities = ner_results.get('entities', [])
        if not entities:
            logger.warning(f"未识别到任何医疗术语")
            return {"message": "未识别到任何医疗术语", "standardized_terms": []}

        # 标准化每个实体
        logger.info(f"开始标准化 {len(entities)} 个识别到的实体")
        standardized_results = []
        for entity in entities:
            std_result = standardization_service.search_similar_terms(entity['word'])
            standardized_results.append({
                "original_term": entity['word'],
                "entity_group": entity['entity_group'],
                "standardized_results": std_result
            })
            logger.debug(f"标准化实体 '{entity['word']}' 完成")

        logger.info(f"医疗术语标准化完成，共处理 {len(entities)} 个术语")
        return {
            "message": f"已识别并标准化 {len(entities)} 个医疗术语",
            "standardized_terms": standardized_results
        }

    except Exception as e:
        error_msg = f"术语标准化处理过程中发生错误: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

# API 端点：命名实体识别
@app.post("/api/ner")
async def ner(input: TextInput):
    try:
        logger.info(f"Received NER request: text={input.text}, options={input.options}, termTypes={input.termTypes}")
        results = ner_service.process(input.text, input.options, input.termTypes)
        return results
    except Exception as e:
        logger.error(f"Error in NER processing: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# API 端点：拼写纠正
@app.post("/api/corr")
async def correct_notes(input: CorrInput):
    try:
        if input.method == "correct_spelling":  # 拼写纠正
            return corr_service.correct_spelling(input.text, input.llmOptions)
        elif input.method == "add_mistakes":  # 添加错误（测试用）
            return corr_service.add_mistakes(input.text, input.errorOptions)
        else:
            raise HTTPException(status_code=400, detail="Invalid method")
    except Exception as e:
        logger.error(f"Error in correction processing: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# API 端点：缩写扩展
@app.post("/api/abbr")
async def expand_abbreviations(input: AbbrInput):
    try:
        if input.method == "simple_ollama":  # 简单扩展
            output = abbr_service.simple_ollama_expansion(input.text, input.llmOptions)
            return {"input": input.text, "output": output}
        elif input.method == "query_db_llm_rerank":  # 数据库查询+重排序
            return abbr_service.query_db_llm_rerank(
                input.text, 
                input.context, 
                input.llmOptions,
                input.embeddingOptions
            )
        elif input.method == "llm_rank_query_db":  # LLM扩展+数据库标准化
            return abbr_service.llm_rank_query_db(
                input.text, 
                input.context, 
                input.llmOptions,
                input.embeddingOptions
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid method")
    except Exception as e:
        logger.error(f"Error in abbreviation expansion: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# API 端点：医疗文本生成
@app.post("/api/gen")
async def generate_medical_content(input: GenInput):
    try:
        if input.method == "generate_medical_note":  # 生成病历
            return gen_service.generate_medical_note(
                input.patient_info,
                input.symptoms,
                input.diagnosis,
                input.treatment,
                input.llmOptions
            )
        elif input.method == "generate_differential_diagnosis":  # 生成鉴别诊断
            return gen_service.generate_differential_diagnosis(
                input.symptoms,
                input.llmOptions
            )
        elif input.method == "generate_treatment_plan":  # 生成治疗计划
            return gen_service.generate_treatment_plan(
                input.diagnosis,
                input.patient_info,
                input.llmOptions
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid method")
    except Exception as e:
        logger.error(f"Error in medical content generation: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# API 端点：自然语言转SQL
@app.post("/api/text2sql")
async def text_to_sql(input: Text2SQLInput):
    """
    自然语言转SQL API端点
    将自然语言问题转换为SQL查询语句
    
    Args:
        input: Text2SQLInput - 包含自然语言问题和可选的期望SQL的请求体
    
    Returns:
        dict: 包含生成的SQL和评估结果的响应
    """
    try:
        logger.info(f"收到自然语言转SQL请求: 问题='{input.question}'")
        
        # 处理自然语言到SQL的转换
        result = text2sql_service.process(input.question, input.expected_sql)
        
        return {
            "success": True,
            "data": result,
            "message": "自然语言转SQL处理成功"
        }
    except Exception as e:
        logger.error(f"自然语言转SQL处理失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"自然语言转SQL处理失败: {str(e)}")

# 启动服务器
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
