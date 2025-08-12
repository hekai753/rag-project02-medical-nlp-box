@echo off

rem 安装必要的依赖
pip install -r requirements_win.txt

rem 提示用户输入模型路径
set /p model_path="请输入OpenVINO模型路径 (.xml文件): "

rem 提示用户选择设备
set /p device="请选择设备 (CPU/NPU，默认NPU): "
if "%device%"=="" set device=NPU

rem 提示用户输入测试文本
set /p input_text="请输入测试文本 (默认: 这是一个测试句子，用于评估模型性能。): "
if "%input_text%"=="" set input_text=这是一个测试句子，用于评估模型性能。

rem 提示用户输入测试运行次数
set /p num_runs="请输入测试运行次数 (默认: 5): "
if "%num_runs%"=="" set num_runs=5

rem 运行测试工具
python backend\tools\test_openvino_npu.py --model-path %model_path% --device %device% --input-text "%input_text%" --num-runs %num_runs%

pause