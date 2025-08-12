from transformers import pipeline
import torch
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FinanceNERService:
    """
    金融术语命名实体识别服务
    使用专门的金融NER模型进行金融文本的实体识别
    """
    def __init__(self):
        # 初始化NER模型，使用GPU如果可用
        try:
            # 尝试加载中文通用NER模型
            self.pipe = pipeline("token-classification",
                               model="hfl/chinese-roberta-wwm-ext",
                               aggregation_strategy='simple',
                               device=0 if torch.cuda.is_available() else -1)
            logger.info("成功加载中文通用NER模型: hfl/chinese-roberta-wwm-ext")
        except Exception as e:
            logger.warning(f"加载中文通用NER模型失败: {e}")
            # 尝试加载备用模型
            try:
                self.pipe = pipeline("token-classification",
                                   model="uer/roberta-base-finetuned-cluener2020-chinese",
                                   aggregation_strategy='simple',
                                   device=0 if torch.cuda.is_available() else -1)
                logger.info("成功加载备用通用中文NER模型: uer/roberta-base-finetuned-cluener2020-chinese")
            except Exception as e2:
                logger.error(f"加载备用模型也失败: {e2}")
                raise RuntimeError("无法加载任何NER模型，请检查网络连接和模型可用性")

    def process(self, text, options=None, term_types=None):
        """
        处理输入文本，识别金融术语实体
        
        Args:
            text: 输入文本
            options: 处理选项，如是否合并相关实体
            term_types: 需要识别的术语类型，可以是列表或字典
            
        Returns:
            包含识别出的实体和原始文本的字典
        """
        # 设置默认参数
        if options is None:
            options = {'combineRelatedEntities': False}
        if term_types is None:
            term_types = []
        # 如果term_types是字典，将其转换为列表
        if isinstance(term_types, dict):
            # 检查是否包含'ALL'键且值为True
            if term_types.get('ALL', False):
                term_types = ['ALL']
            else:
                term_types = [k for k, v in term_types.items() if v]

        # 使用模型进行实体识别
        result = self.pipe(text)
        
        # 确保结果是实体列表
        if isinstance(result, dict):
            result = result.get('entities', [])
        
        # 合并相关实体
        combined_result = self._combine_entities(result, text, options)
        
        # 移除重叠实体
        non_overlapping_result = self._remove_overlapping_entities(combined_result)
        
        # 根据术语类型过滤实体
        filtered_result = self._filter_entities(non_overlapping_result, term_types)
        
        return {
            "text": text,
            "entities": filtered_result
        }

    def _combine_entities(self, result, text, options):
        """
        合并相关的实体，如金融产品和金额
        """
        combined_result = []
        i = 0
        while i < len(result):
            entity = result[i]
            entity['score'] = float(entity['score'])

            # 扩展支持的实体类型列表
            if options.get('combineRelatedEntities') and entity['entity_group'] in ['PRODUCT', 'ORG', 'MONEY', 'DATE', 'PER', 'LOC', 'TIME', 'PERCENT', 'NUM']:
                # 检查并合并相关实体
                combined_entity = self._try_combine_with_related_entity(result, i, text)
                if combined_entity:
                    combined_result.append(combined_entity)
                    i += 1
                    continue
            combined_result.append(entity)
            i += 1
        return combined_result

    def _try_combine_with_related_entity(self, result, i, text):
        """
        尝试将当前实体与相关实体合并
        """
        # 检查前后实体，这里可以根据金融实体的特点定制合并规则
        # 例如，将产品和金额合并
        current_entity = result[i]
        
        # 检查后一个实体是否是金额
        if i < len(result) - 1 and current_entity['entity_group'] == 'PRODUCT' and result[i+1]['entity_group'] == 'MONEY':
            return self._create_combined_entity(current_entity, result[i+1], text, 'PRODUCT_AMOUNT')
        # 检查后一个实体是否是机构
        elif i < len(result) - 1 and current_entity['entity_group'] == 'ORG' and result[i+1]['entity_group'] == 'PRODUCT':
            return self._create_combined_entity(current_entity, result[i+1], text, 'ORG_PRODUCT')
        return None

    def _create_combined_entity(self, entity1, entity2, text, group_name):
        """
        创建合并后的实体
        """
        start = min(entity1['start'], entity2['start'])
        end = max(entity1['end'], entity2['end'])
        word = text[start:end]
        return {
            'entity_group': group_name,
            'word': word,
            'start': start,
            'end': end,
            'score': (entity1['score'] + entity2['score']) / 2,
            'original_entities': [entity1, entity2]
        }

    def _remove_overlapping_entities(self, entities):
        """
        移除重叠的实体，保留得分最高的
        """
        if not entities:
            return []

        # 按起始位置排序，结束位置倒序，得分倒序
        sorted_entities = sorted(entities, key=lambda x: (x['start'], -x['end'], -x['score']))
        non_overlapping = []
        last_end = -1

        for entity in sorted_entities:
            if entity['start'] >= last_end:
                non_overlapping.append(entity)
                last_end = entity['end']

        return non_overlapping

    def _filter_entities(self, entities, term_types):
        """
        根据术语类型过滤实体
        如果term_types包含'ALL'，则返回所有实体
        """
        if not term_types or 'ALL' in term_types:
            return entities

        filtered = []
        for entity in entities:
            if entity['entity_group'] in term_types:
                filtered.append(entity)

        return filtered