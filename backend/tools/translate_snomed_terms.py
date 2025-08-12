#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SNOMED CT术语自动翻译工具
用于将SNOMED CT术语自动翻译成中文
"""

import pandas as pd
import logging
import os
from tqdm import tqdm
import time
import json
# 新增导入用于联网翻译
import requests
import hashlib
import urllib.parse
import random

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 常见医学术语翻译映射表
MEDICAL_TERM_MAP = {
    # 解剖结构相关
    "structure": "结构",
    "entire": "整体",
    "left": "左",
    "right": "右",
    "upper": "上",
    "lower": "下",
    "anterior": "前",
    "posterior": "后",
    "superior": "上",
    "inferior": "下",
    "medial": "内侧",
    "lateral": "外侧",
    "proximal": "近端",
    "distal": "远端",
    "first": "第一",
    "second": "第二",
    "third": "第三",
    "fourth": "第四",
    "fifth": "第五",
    "sixth": "第六",
    "seventh": "第七",
    "eighth": "第八",
    "ninth": "第九",
    "tenth": "第十",
    "eleventh": "第十一",
    "twelfth": "第十二",
    "thoracic": "胸椎",
    "lumbar": "腰椎",
    "cervical": "颈椎",
    "coccygeal": "尾椎",
    
    # 疾病相关
    "disorder": "疾病",
    "disease": "疾病",
    "condition": "状况",
    "syndrome": "综合征",
    "infection": "感染",
    "inflammation": "炎症",
    "neoplasm": "新生物",
    "malignant": "恶性的",
    "benign": "良性的",
    "tumor": "肿瘤",
    "cancer": "癌",
    "carcinoma": "癌",
    "sarcoma": "肉瘤",
    "adenoma": "腺瘤",
    "abscess": "脓肿",
    "edema": "水肿",
    "atrophy": "萎缩",
    "hypertrophy": "肥大",
    "necrosis": "坏死",
    "infarction": "梗死",
    "embolism": "栓塞",
    "thrombosis": "血栓形成",
    "aneurysm": "动脉瘤",
    "stenosis": "狭窄",
    "occlusion": "闭塞",
    "perforation": "穿孔",
    
    # 症状体征
    "finding": "发现",
    "symptom": "症状",
    "sign": "体征",
    "pain": "疼痛",
    "fever": "发热",
    "swelling": "肿胀",
    "weakness": "无力",
    "numbness": "麻木",
    "paralysis": "麻痹",
    "feature": "特征",
    
    # 检查测量
    "measurement": "测量",
    "level": "水平",
    "count": "计数",
    "test": "测试",
    "assay": "测定",
    "screening": "筛查",
    "examination": "检查",
    "evaluation": "评估",
    "monitoring": "监测",
    
    # 治疗操作
    "procedure": "程序",
    "operation": "手术",
    "surgery": "外科手术",
    "therapy": "治疗",
    "treatment": "治疗",
    "repair": "修复",
    "reconstruction": "重建",
    "excision": "切除",
    "removal": "移除",
    "insertion": "插入",
    "replacement": "置换",
    "graft": "移植",
    "biopsy": "活检",
    "endoscopy": "内镜检查",
    "radiography": "X线摄影",
    "scan": "扫描",
    "angiography": "血管造影",
    "recording": "记录",
    "stretching": "拉伸",
    
    # 药物相关
    "product": "产品",
    "containing": "含",
    "substance": "物质",
    "agent": "剂",
    "tablet": "片剂",
    "capsule": "胶囊",
    "injection": "注射剂",
    "solution": "溶液",
    "oral": "口服",
    "intravenous": "静脉注射",
    "topical": "外用",
    "ocular": "眼部",
    "mg": "毫克",
    "microgram": "微克",
    "milligram": "毫克",
    "gram": "克",
    "unit": "单位",
    "dose": "剂量",
    "form": "剂型",
    
    # 微生物
    "organism": "有机体",
    "bacteria": "细菌",
    "virus": "病毒",
    "fungus": "真菌",
    "parasite": "寄生虫",
    "species": "种",
    "genus": "属",
    "family": "科",
    "phylum": "门",
    
    # 其他
    "accident": "意外",
    "poisoning": "中毒",
    "allergy": "过敏",
    "fracture": "骨折",
    "dislocation": "脱位",
    "sprain": "扭伤",
    "strain": "拉伤",
    "vaccination": "疫苗接种",
    "antibody": "抗体",
    "antigen": "抗原",
    "vaccine": "疫苗",
    "encounter": "接触",
    "referral": "转诊",
    "absent": "缺失",
    "present": "存在",
    "normal": "正常",
    "abnormal": "异常",
    "increased": "增加",
    "decreased": "减少",
    "high": "高",
    "low": "低"
}

# 特殊术语翻译映射
SPECIAL_TERMS = {
    "SNOMED": "SNOMED",
    "FSN": "正式名称",
    "IgG": "免疫球蛋白G",
    "IgM": "免疫球蛋白M",
    "CT": "计算机断层扫描",
    "MRI": "磁共振成像",
    "X-ray": "X线",
    "SOB": "呼吸困难",
    "Dyspnea": "呼吸困难",
    "HIV": "人类免疫缺陷病毒",
    "AIDS": "获得性免疫缺陷综合征",
    "DNA": "脱氧核糖核酸",
    "RNA": "核糖核酸",
    "PCR": "聚合酶链反应",
    "BMI": "体重指数",
    "BP": "血压",
    "HR": "心率",
    "ECG": "心电图",
    "EEG": "脑电图",
    "CBC": "全血细胞计数",
    "WBC": "白细胞",
    "RBC": "红细胞",
    "Hb": "血红蛋白",
    "Hct": "血细胞比容",
    "Plt": "血小板"
}

# 完整术语翻译映射
COMPLETE_TERMS = {
    "Post diphtheria, tetanus and pertussis vaccination fever": "白喉、破伤风和百日咳疫苗接种后发热",
    "Tympanoplasty type V with fenestra in semicircular canal": "带半规管瘘管的鼓室成形术V型",
    "Primary malignant neoplasm of peripheral nerves of abdomen": "腹部周围神经原发性恶性肿瘤",
    "Periungual fibroma": "甲周纤维瘤",
    "Swelling feature": "肿胀特征",
    "Plasma cortisol measurement": "血浆皮质醇测量",
    "Nocardioides deserti": "沙漠诺卡氏菌",
    "Pharyngobasilar fascia": "咽基底筋膜",
    "Phylum Mollusca": "软体动物门",
    "Entire first coccygeal vertebra": "第一尾椎整体",
    "Reconstruction of eyelid with mucous membrane flap": "粘膜瓣眼睑重建术",
    "Salmonella Kibi": "奇比沙门氏菌",
    "Irritable Bowel Syndrome - Symptom Severity Scale score": "肠易激综合征-症状严重程度评分",
    "Requirement for domiciliary service": "需要居家服务",
    "Trifolium pratense poisoning": "红三叶草中毒",
    "Left ventricular recording": "左心室记录",
    "Administration of first dose of poliomyelitis and tetanus vaccine": "脊髓灰质炎和破伤风疫苗首剂给药",
    "Structure of left external iliac artery": "左髂外动脉结构",
    "Closed multiple fractures of lower limb AND ribs": "下肢和肋骨闭合性多发骨折",
    "Coxiellaceae": "柯克斯体科",
    "Congenital jejunal stenosis": "先天性空肠狭窄",
    "Middle ear prosthesis absent": "中耳假体缺失",
    "Entire upper dental arch": "上牙弓整体",
    "Fenchone": "茴香酮",
    "Tragacanth": "黄芪胶",
    "Japanese encephalitis virus IgG antibody measurement": "日本脑炎病毒IgG抗体测量",
    "Unequal reflexes": "反射不等",
    "Hyaluronic acid level": "透明质酸水平",
    "Normal periapical tissue": "正常根尖周组织",
    "Vaccinia virus antigen": "痘苗病毒抗原",
    "Arterial bypass graft of thoracic artery using arterial graft": "使用动脉移植物的胸动脉旁路移植术",
    "Shoulder stretching": "肩部拉伸",
    "Loose body of joint of toe": "足趾关节游离体",
    "Enophthalmos of bilateral eyes due to silent sinus syndrome": "寂静窦综合征导致的双眼眼球内陷",
    "Local exogenous pigmentation of mucosa of hard palate": "硬腭粘膜局部外源性色素沉着",
    "Plain X-ray of bilateral wrists": "双腕部X线平片",
    "Gouty tophus of tendon": "痛风性腱鞘痛风石",
    "Extravascular hemolysis": "血管外溶血",
    "Sign": "体征",
    "Repair of pulmonary vein": "肺静脉修复术",
    "Dilated cardiomyopathy due to taurine deficiency": "牛磺酸缺乏性扩张型心肌病",
    "Structure of external granular layer of temporal lobe": "颞叶外颗粒层结构",
    "Finding of cellularity of cervical mucous": "宫颈粘液细胞丰富度检查结果",
    "Gait": "步态",
    "Nonverbal learning disorder": "非语言学习障碍",
    "Arthritis of left hip": "左髋关节炎",
    "Glasgow Antipsychotic Side-effect Scale": "格拉斯哥抗精神病药物副作用量表",
    "Apexification/recalcification": "根尖形成术/再钙化",
    "Structure of inferior articular process of twelfth thoracic vertebra": "第十二胸椎下关节突结构",
    "Bismuth": "铋",
    "Percentage of readings below level 2 hypoglycaemic threshold to total self-monitored capillary blood glucose readings using blood glucose meter": "使用血糖仪自我监测毛细血管血糖读数中低于2级低血糖阈值的读数百分比",
    "Meningitis B vaccination invitation first letter": "脑膜炎B疫苗接种邀请第一封信",
    "Referral for gastroscopy": "胃镜检查转诊",
    "Accident caused by hand woodworking tool": "手工木工工具事故",
    "Structure of inferior articular process of first thoracic vertebra": "第一胸椎下关节突结构",
    "Fluoroscopic angiography of thoracic aorta with contrast with insertion of tapered stent graft": "带锥形支架移植物插入的胸主动脉造影",
    "Calculus magnesium ammonium phosphate content": "磷酸铵镁结石含量",
    "Olodaterol- and tiotropium-containing product": "含奥达特罗和噻托溴铵的产品",
    "Measurement of Toxoplasma species IgM antibody": "弓形虫IgM抗体测量",
    "Email encounter from caregiver": "照护者电子邮件接触",
    "Naphazoline and pheniramine only product in ocular dose form": "盐酸萘甲唑啉和马来酸苯iramine眼用制剂",
    "Isoniazid and pyrazinamide and rifampin only product in oral dose form": "异烟肼、吡嗪酰胺和利福平口服制剂"
}

def load_existing_translations(translation_file):
    """
    加载已有的翻译文件
    """
    if os.path.exists(translation_file):
        df = pd.read_csv(translation_file, dtype=str)
        return dict(zip(df['concept_name'], df['chinese_translation']))
    return {}

# 新增联网翻译函数
def online_translate(text, source_lang='en', target_lang='zh'):
    """
    使用在线翻译服务翻译文本
    这里使用百度翻译API作为示例
    """
    try:
        # 百度翻译API配置（需要替换为实际的appid和secret_key）
        appid = '20200628000507947'  # 替换为你的百度翻译APPID
        secret_key = '6iRL3rlVpOhEYiBfZOt1'  # 替换为你的百度翻译密钥
        
        # 如果没有配置API密钥，则返回原文
        if appid == 'your_appid_here' or secret_key == 'your_secret_key_here':
            logger.warning(f"未配置百度翻译API密钥，无法进行在线翻译: {text}")
            return text
        
        # 构造请求参数
        url = 'https://fanyi-api.baidu.com/api/trans/vip/translate'
        salt = random.randint(32768, 65536)
        sign_str = appid + text + str(salt) + secret_key
        sign = hashlib.md5(sign_str.encode('utf-8')).hexdigest()
        
        params = {
            'q': text,
            'from': source_lang,
            'to': target_lang,
            'appid': appid,
            'salt': salt,
            'sign': sign
        }
        
        # 发送请求
        response = requests.get(url, params=params, timeout=5)
        result = response.json()
        
        # 解析结果
        if 'trans_result' in result:
            return result['trans_result'][0]['dst']
        else:
            logger.warning(f"在线翻译失败: {text}, 错误信息: {result}")
            return text
    except Exception as e:
        logger.warning(f"在线翻译出错: {text}, 错误: {str(e)}")
        return text
    # 添加延迟以避免请求过于频繁
    finally:
        time.sleep(1)

def simple_medical_translate(text):
    """
    简单的医学术语翻译函数
    """
    # 检查是否有完整术语翻译
    if text in COMPLETE_TERMS:
        return COMPLETE_TERMS[text]
    
    # 处理特殊术语
    for term, translation in SPECIAL_TERMS.items():
        text = text.replace(term, translation)
    
    # 分割文本为单词进行翻译
    words = text.replace(',', ' ,').replace('(', ' (').replace(')', ' )').replace('-', ' - ').replace(':', ' : ').split()
    translated_words = []
    
    i = 0
    while i < len(words):
        word = words[i]
        
        # 处理标点符号
        if word in [',', '(', ')', ':', ';', '-', '.']:
            translated_words.append(word)
            i += 1
            continue
            
        # 尝试匹配多个词的术语
        translated = False
        for j in range(min(5, len(words) - i), 0, -1):  # 最多匹配5个词
            phrase = ' '.join(words[i:i+j]).lower()
            for term, translation in MEDICAL_TERM_MAP.items():
                if term.lower() == phrase:
                    translated_words.append(translation)
                    i += j
                    translated = True
                    break
            if translated:
                break
        
        # 如果没有找到映射，保持原样
        if not translated:
            translated_words.append(words[i])
            i += 1
    
    # 重新组合翻译后的文本
    translated_text = ''.join(translated_words)
    translated_text = translated_text.replace(' ,', ',').replace(' (', '(').replace(' )', ')').replace(' - ', '-').replace(' : ', ':')
    
    return translated_text

def translate_snomed_terms(snomed_file, translation_file, output_file):
    """
    翻译SNOMED术语并生成完整的翻译文件
    """
    logger.info("开始翻译SNOMED术语...")
    
    # 加载SNOMED数据
    logger.info(f"加载SNOMED数据文件: {snomed_file}")
    snomed_df = pd.read_csv(snomed_file, dtype=str, low_memory=False)
    
    # 加载已有的翻译
    existing_translations = load_existing_translations(translation_file)
    logger.info(f"已加载 {len(existing_translations)} 条现有翻译")
    
    # 准备翻译数据
    translations = []
    processed_count = 0
    online_translated_count = 0  # 新增计数器
    
    # 添加标题行
    translations.append(["concept_name", "chinese_translation"])
    
    # 处理每个术语
    for idx, row in tqdm(snomed_df.iterrows(), total=len(snomed_df), desc="翻译术语"):
        concept_name = row['concept_name']
        
        # 跳过标题行
        if concept_name == "concept_name":
            continue
            
        # 检查是否已有翻译
        if concept_name in existing_translations and existing_translations[concept_name]:
            chinese_translation = existing_translations[concept_name]
        else:
            # 先尝试字典翻译
            chinese_translation = simple_medical_translate(concept_name)
            
            # 如果字典翻译结果和原文一致，尝试在线翻译
            if chinese_translation == concept_name:
                logger.info(f"字典未找到翻译，使用在线翻译: {concept_name}")
                chinese_translation = online_translate(concept_name)
                online_translated_count += 1
                
            processed_count += 1
        
        translations.append([concept_name, chinese_translation])
    
    # 保存翻译结果
    translation_df = pd.DataFrame(translations[1:], columns=translations[0])
    translation_df.to_csv(output_file, index=False, encoding='utf-8')
    
    logger.info(f"翻译完成! 总共处理了 {processed_count} 个新术语，其中 {online_translated_count} 个使用在线翻译，结果保存到: {output_file}")
    logger.info(f"翻译文件包含 {len(translation_df)} 行数据")

def main():
    """
    主函数
    """
    # 文件路径
    snomed_file = "data/SNOMED_5000.csv"
    translation_file = "data/snomed_translations.csv"
    output_file = "data/snomed_translations_complete.csv"
    
    # 执行翻译
    translate_snomed_terms(snomed_file, translation_file, output_file)

if __name__ == "__main__":
    main()