// API 配置文件
const API_BASE_URL = 'http://localhost:8010';

export const API_ENDPOINTS = {
  ABBR: `${API_BASE_URL}/api/abbr`,
  CORR: `${API_BASE_URL}/api/corr`,
  GEN: `${API_BASE_URL}/api/gen`,
  NER: `${API_BASE_URL}/api/ner`,
  STD: `${API_BASE_URL}/api/std`
};

export default API_ENDPOINTS;