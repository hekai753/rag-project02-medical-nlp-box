import openai
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeepSeekNERService:
    """
    使用 siliconflow 兼容 openai 接口的 deepseek-ai/DeepSeek-R1-0528-Qwen3-8B 进行医学NER
    """
    def __init__(self, api_base, api_key):
        openai.api_base = api_base
        openai.api_key = api_key
        self.model = "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B"

    def process(self, text, options, term_types):
        prompt = (
            "请从下面的文本中抽取所有医学命名实体。每个实体请返回如下JSON字段："
            "entity_group（类型，如DISEASE、SYMPTOM、DRUG等），"
            "word（实体文本），"
            "start（起始字符索引），"
            "end（结束字符索引），"
            "score（置信度，0-1）。"
            "只返回JSON数组。"
            f"文本：{text}"
        )
        try:
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=1024,
            )
            entities = json.loads(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"DeepSeek NER API 调用失败: {e}")
            entities = []
        # 后处理（合并、去重、过滤）可复用原有 NERService 的实现
        combined_result = self._combine_entities(entities, text, options)
        non_overlapping_result = self._remove_overlapping_entities(combined_result)
        filtered_result = self._filter_entities(non_overlapping_result, term_types)
        return {
            "text": text,
            "entities": filtered_result
        }

    # 下面三个方法可直接从 ner_service.py 复制
    def _combine_entities(self, result, text, options):
        combined_result = []
        i = 0
        while i < len(result):
            entity = result[i]
            entity['score'] = float(entity['score'])
            if options.get('combineBioStructure') and entity['entity_group'] in ['SIGN_SYMPTOM', 'DISEASE_DISORDER']:
                combined_entity = self._try_combine_with_bio_structure(result, i, text)
                if combined_entity:
                    combined_result.append(combined_entity)
                    i += 1
                    continue
            combined_result.append(entity)
            i += 1
        return combined_result

    def _try_combine_with_bio_structure(self, result, i, text):
        if i > 0 and result[i-1]['entity_group'] == 'BIOLOGICAL_STRUCTURE':
            return self._create_combined_entity(result[i-1], result[i], text)
        elif i < len(result) - 1 and result[i+1]['entity_group'] == 'BIOLOGICAL_STRUCTURE':
            return self._create_combined_entity(result[i], result[i+1], text)
        return None

    def _create_combined_entity(self, entity1, entity2, text):
        start = min(entity1['start'], entity2['start'])
        end = max(entity1['end'], entity2['end'])
        word = text[start:end]
        return {
            'entity_group': 'COMBINED_BIO_SYMPTOM',
            'word': word,
            'start': start,
            'end': end,
            'score': (entity1['score'] + entity2['score']) / 2,
            'original_entities': [entity1, entity2]
        }

    def _remove_overlapping_entities(self, entities):
        sorted_entities = sorted(entities, key=lambda x: (x['start'], -x['end'], -x['score']))
        non_overlapping = []
        last_end = -1
        i = 0
        while i < len(sorted_entities):
            current = sorted_entities[i]
            if current['start'] >= last_end:
                non_overlapping.append(current)
                last_end = current['end']
                i += 1
            else:
                same_span = [current]
                j = i + 1
                while j < len(sorted_entities) and sorted_entities[j]['start'] == current['start'] and sorted_entities[j]['end'] == current['end']:
                    same_span.append(sorted_entities[j])
                    j += 1
                best_entity = max(same_span, key=lambda x: x['score'])
                if best_entity['end'] > last_end:
                    non_overlapping.append(best_entity)
                    last_end = best_entity['end']
                i = j
        return non_overlapping

    def _filter_entities(self, entities, term_types):
        filtered_result = []
        for entity in entities:
            if term_types.get('allMedicalTerms', False):
                filtered_result.append(entity)
            elif (term_types.get('symptom', False) and entity['entity_group'] in ['SIGN_SYMPTOM', 'COMBINED_BIO_SYMPTOM']) or \
                 (term_types.get('disease', False) and entity['entity_group'] == 'DISEASE_DISORDER') or \
                 (term_types.get('therapeuticProcedure', False) and entity['entity_group'] == 'THERAPEUTIC_PROCEDURE'):
                filtered_result.append(entity)
        return filtered_result 