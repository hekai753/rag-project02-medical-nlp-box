from modelscope import AutoTokenizer
# from transformers import AutoTokenizer
from optimum.intel import OVModelForCausalLM

model_id = "OpenVINO/qwen3-1.7b-int4-ov"
model_path = "D:\modelscope_model_path\hub\OpenVINO\Qwen3-1___7B-int4-ov"
tokenizer = AutoTokenizer.from_pretrained(model_id)
# model = OVModelForCausalLM.from_pretrained(model_id)
model = OVModelForCausalLM.from_pretrained(model_path)

inputs = tokenizer("你是谁，你使用了什么模型", return_tensors="pt")

outputs = model.generate(**inputs, max_length=200)
text = tokenizer.batch_decode(outputs)[0]
print(text)
