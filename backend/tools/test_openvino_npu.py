import logging
import time
import argparse
import torch
from openvino.runtime import Core
from transformers import AutoTokenizer

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class OpenVINONPUTester:
    def __init__(self, model_path, device='CPU'):
        """
        初始化OpenVINO模型测试器
        :param model_path: OpenVINO模型路径
        :param device: 设备类型 ('CPU', 'NPU'等)
        """
        self.model_path = model_path
        self.device = device
        self.core = Core()
        self.model = None
        self.tokenizer = None
        self.compiled_model = None
        
    def load_model(self):
        """加载OpenVINO模型和对应的tokenizer"""
        try:
            logging.info(f"从{self.model_path}加载OpenVINO模型")
            self.model = self.core.read_model(model=self.model_path)
            
            # 检查是否支持NPU
            available_devices = self.core.available_devices
            logging.info(f"可用设备: {available_devices}")
            
            if 'NPU' in available_devices and self.device == 'NPU':
                logging.info("使用NPU加速")
                # 设置NPU配置
                self.compiled_model = self.core.compile_model(self.model, 'NPU')
            else:
                logging.info(f"使用{self.device}设备")
                self.compiled_model = self.core.compile_model(self.model, self.device)
            
            # 加载tokenizer
            logging.info("加载tokenizer")
            # 假设使用的是Qwen模型的tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B", trust_remote_code=True)
            
            return True
        except Exception as e:
            logging.error(f"加载模型失败: {e}")
            return False

    def test_performance(self, input_text, num_runs=5):
        """
        测试模型性能
        :param input_text: 输入文本
        :param num_runs: 运行次数
        :return: 平均推理时间(秒)
        """
        if not self.compiled_model or not self.tokenizer:
            logging.error("模型或tokenizer未加载")
            return None
        
        try:
            # 预处理输入
            inputs = self.tokenizer(input_text, return_tensors="pt")
            input_ids = inputs['input_ids'].numpy()
            attention_mask = inputs['attention_mask'].numpy()
            
            # 获取模型输出节点
            output_key = self.compiled_model.outputs[0]
            
            # 预热运行
            logging.info("预热模型...")
            for _ in range(2):
                self.compiled_model([input_ids, attention_mask])
            
            # 性能测试
            logging.info(f"进行{num_runs}次推理测试...")
            total_time = 0
            for i in range(num_runs):
                start_time = time.time()
                outputs = self.compiled_model([input_ids, attention_mask])
                end_time = time.time()
                inference_time = end_time - start_time
                total_time += inference_time
                logging.info(f"运行 {i+1}/{num_runs}: {inference_time:.4f}秒")
            
            avg_time = total_time / num_runs
            logging.info(f"平均推理时间: {avg_time:.4f}秒")
            
            # 处理输出
            generated_ids = outputs[output_key]
            generated_text = self.tokenizer.decode(generated_ids[0], skip_special_tokens=True)
            logging.info(f"模型输出: {generated_text}")
            
            return avg_time
        except Exception as e:
            logging.error(f"性能测试失败: {e}")
            return None

def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='测试OpenVINO模型在NPU上的性能')
    parser.add_argument('--model-path', type=str, required=True,
                        help='OpenVINO模型路径 (.xml文件)')
    parser.add_argument('--device', type=str, default='NPU', choices=['CPU', 'NPU'],
                        help='设备类型 (CPU或NPU)')
    parser.add_argument('--input-text', type=str, default='这是一个测试句子，用于评估模型性能。',
                        help='测试输入文本')
    parser.add_argument('--num-runs', type=int, default=5,
                        help='测试运行次数')
    return parser.parse_args()

if __name__ == '__main__':
    """主函数"""
    args = parse_args()
    
    tester = OpenVINONPUTester(
        model_path=args.model_path,
        device=args.device
    )
    
    # 加载模型
    if tester.load_model():
        # 测试性能
        avg_time = tester.test_performance(
            input_text=args.input_text,
            num_runs=args.num_runs
        )
        
        if avg_time is not None:
            logging.info(f"测试完成。在{args.device}上的平均推理时间: {avg_time:.4f}秒")
        else:
            logging.error("性能测试失败")
    else:
        logging.error("模型加载失败")