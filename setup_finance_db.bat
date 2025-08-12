@echo off

echo 正在创建金融术语向量数据库...

:: 检查虚拟环境是否存在
if not exist venv (
    echo 虚拟环境不存在，请先运行setup_windows.bat
    pause
    exit /b 1
)

:: 激活虚拟环境
call venv\Scripts\activate

:: 确保后端目录存在
if not exist backend (
    echo 后端目录不存在，请检查项目结构
    pause
    exit /b 1
)

:: 确保数据文件存在
if not exist backend\data\万条金融标准术语.csv (
    echo 金融术语数据文件不存在: backend\data\万条金融标准术语.csv
    pause
    exit /b 1
)

:: 运行创建金融数据库的脚本
cd backend\tools
python create_finance_chromadb.py ^
    --file-path ../data/万条金融标准术语.csv ^
    --db-path ../db/finance_bge_m3.db ^
    --collection-name finance_terms

:: 检查是否成功
if %ERRORLEVEL% EQU 0 (
    echo 金融术语向量数据库创建成功！
    echo 数据库位置: backend\db\finance_bge_m3.db
    echo 集合名称: finance_terms
) else (
    echo 创建金融术语向量数据库时出错
    pause
    exit /b 1
)

cd ../..

echo 金融术语数据库设置完成。
 pause