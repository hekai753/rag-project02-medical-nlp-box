@echo off
cd /d d:\Work\rag-project02-medical-nlp-box
call conda activate openvino_env

REM 安装必要的依赖
pip install optimum optimum-intel transformers

REM 运行测试脚本
python backend\tools\test_qianwen_openvino.py

pause