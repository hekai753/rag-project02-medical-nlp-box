#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
从 YAML 文件读取 DDL 语句并在 MySQL 中创建 Sakila 数据库表
"""

import yaml
import pymysql
import os
import logging
from typing import Dict, List
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 数据库连接配置
load_dotenv()

DB_CONFIG = {
    'host': os.getenv("MYSQL_HOST", "localhost"),
    'port': int(os.getenv("MYSQL_PORT", "3306")),
    'user': os.getenv("MYSQL_USER", "root"),
    'password': os.getenv("MYSQL_PASSWORD", "password"),
    'charset': 'utf8mb4'
}

# 数据库名称
DATABASE_NAME = 'sakila'

def connect_to_mysql() -> pymysql.Connection:
    """连接到 MySQL 服务器"""
    try:
        connection = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            charset=DB_CONFIG['charset']
        )
        logger.info("成功连接到 MySQL 服务器")
        return connection
    except Exception as e:
        logger.error(f"连接 MySQL 服务器失败: {e}")
        raise

def create_database_if_not_exists(connection: pymysql.Connection) -> None:
    """创建数据库（如果不存在）"""
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
            logger.info(f"数据库 {DATABASE_NAME} 已创建或已存在")
    except Exception as e:
        logger.error(f"创建数据库失败: {e}")
        raise

def load_ddl_statements(yaml_file_path: str) -> Dict[str, str]:
    """从 YAML 文件加载 DDL 语句"""
    try:
        with open(yaml_file_path, 'r', encoding='utf-8') as file:
            ddl_statements = yaml.safe_load(file)
        logger.info(f"从 {yaml_file_path} 加载了 {len(ddl_statements)} 个 DDL 语句")
        return ddl_statements
    except Exception as e:
        logger.error(f"加载 YAML 文件失败: {e}")
        raise

def separate_tables_and_views(ddl_statements: Dict[str, str]) -> tuple[List[tuple], List[tuple]]:
    """分离表和视图的 DDL 语句"""
    tables = []
    views = []
    
    for name, ddl in ddl_statements.items():
        if ddl.strip().upper().startswith('CREATE TABLE'):
            tables.append((name, ddl))
        elif ddl.strip().upper().startswith('CREATE VIEW') or 'SQL SECURITY' in ddl:
            views.append((name, ddl))
        else:
            # 默认认为是表
            tables.append((name, ddl))
    
    logger.info(f"识别出 {len(tables)} 个表和 {len(views)} 个视图")
    return tables, views

def execute_ddl_statements(connection: pymysql.Connection, statements: List[tuple], statement_type: str) -> None:
    """执行 DDL 语句"""
    success_count = 0
    failed_count = 0
    
    with connection.cursor() as cursor:
        # 使用 sakila 数据库
        cursor.execute(f"USE {DATABASE_NAME}")
        
        for name, ddl in statements:
            try:
                # 执行 DDL 语句
                cursor.execute(ddl)
                logger.info(f"成功创建 {statement_type}: {name}")
                success_count += 1
            except Exception as e:
                logger.error(f"创建 {statement_type} {name} 失败: {e}")
                failed_count += 1
    
    logger.info(f"{statement_type} 创建完成: 成功 {success_count} 个, 失败 {failed_count} 个")

def main():
    """主函数"""
    connection = None
    try:
        # 连接到 MySQL
        connection = connect_to_mysql()
        
        # 创建数据库
        create_database_if_not_exists(connection)
        
        # 加载 DDL 语句
        yaml_file_path = "90-文档-Data/sakila/ddl_statements.yaml"
        ddl_statements = load_ddl_statements(yaml_file_path)
        
        # 分离表和视图
        tables, views = separate_tables_and_views(ddl_statements)
        
        with connection.cursor() as cursor:
            # 使用 sakila 数据库
            cursor.execute(f"USE {DATABASE_NAME}")
            
            # 禁用外键约束检查
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            logger.info("已禁用外键约束检查")
            
            # 先创建表，再创建视图
            execute_ddl_statements(connection, tables, "表")
            execute_ddl_statements(connection, views, "视图")
            
            # 重新启用外键约束检查
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            logger.info("已重新启用外键约束检查")
        
        # 提交事务
        connection.commit()
        logger.info("所有表和视图创建完成")
        
    except Exception as e:
        logger.error(f"执行过程中出现错误: {e}")
        if connection:
            connection.rollback()
    finally:
        if connection:
            connection.close()
            logger.info("数据库连接已关闭")

if __name__ == "__main__":
    main()