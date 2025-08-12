import React, { useState } from 'react';
import { TextInput } from '../components/shared/ModelOptions';
import API_ENDPOINTS from '../config/api';

const FinanceNERPage = () => {
  const [input, setInput] = useState('');
  const [result, setResult] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [termTypes, setTermTypes] = useState({
        PRODUCT: true,
        ORG: true,
        MONEY: true,
        DATE: true,
        PER: true,
        LOC: true,
        TIME: true,
        PERCENT: true,
        NUM: true
      });

      // 计算是否全部选中
      const isAllSelected = Object.values(termTypes).every(Boolean);

      // 处理全选/取消全选
      const handleAllSelect = (e) => {
        const isChecked = e.target.checked;
        const newTermTypes = Object.fromEntries(
          Object.keys(termTypes).map(key => [key, isChecked])
        );
        setTermTypes(newTermTypes);
      };

  const handleTermTypeChange = (e) => {
    const { name, checked } = e.target;
    setTermTypes(prev => ({
      ...prev,
      [name]: checked
    }));
  };

  const handleSubmit = async () => {
    setIsLoading(true);
    setError('');
    setResult('');
    try {
      // 检查是否全部选中
      const requestTermTypes = isAllSelected ? { 'ALL': true } : termTypes;

      const response = await fetch(API_ENDPOINTS.FINANCE_NER, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          text: input,
          termTypes: requestTermTypes,
          options: {
            combineRelatedEntities: true
          }
        }),
      });
      const data = await response.json();
      setResult(JSON.stringify(data, null, 2));
    } catch (error) {
      console.error('Error:', error);
      setError(`发生错误: ${error.message}`);
    }
    setIsLoading(false);
  };

  return (
    <div className="max-w-6xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">金融命名实体识别 🏦</h1>
      <div className="grid grid-cols-3 gap-6">
        {/* 左侧面板：文本输入和实体类型选项 */}
        <div className="col-span-2 bg-white shadow-md rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">输入金融文本</h2>
          <TextInput
            value={input}
            onChange={(e) => setInput(e.target.value)}
            rows={4}
            placeholder="请输入需要识别实体的金融文本..."
          />

          <div className="mt-6">
            <h3 className="text-lg font-medium mb-3">实体类型选择</h3>
            <div className="grid grid-cols-2 gap-2">
              <label className="flex items-center space-x-2 cursor-pointer font-medium">
                <input
                  type="checkbox"
                  checked={isAllSelected}
                  onChange={handleAllSelect}
                  className="form-checkbox text-blue-600"
                />
                <span>全部选择</span>
              </label>
              {Object.entries(termTypes).map(([type, checked]) => (
                <label key={type} className="flex items-center space-x-2 cursor-pointer">
                  <input
                    type="checkbox"
                    name={type}
                    checked={checked}
                    onChange={handleTermTypeChange}
                    className="form-checkbox text-blue-600"
                  />
                  <span>{type === 'PRODUCT' ? '金融产品' : 
                         type === 'ORG' ? '机构' : 
                         type === 'MONEY' ? '金额' : 
                         type === 'DATE' ? '日期' : 
                         type === 'PER' ? '人物' : 
                         type === 'LOC' ? '地点' : 
                         type === 'TIME' ? '时间' : 
                         type === 'PERCENT' ? '百分比' : '数字'}
                  </span>
                </label>
              ))}
            </div>
          </div>

          <button
            onClick={handleSubmit}
            className="bg-blue-500 text-white px-4 py-2 rounded-md hover:bg-blue-600 w-full mt-6"
            disabled={isLoading}
          >
            {isLoading ? '处理中...' : '识别实体'}
          </button>
        </div>

        {/* 右侧面板：金融实体识别说明 */}
        <div className="bg-white shadow-md rounded-lg p-6">
          <h2 className="text-xl font-semibold mb-4">金融命名实体识别说明</h2>
          <div className="space-y-4">
            <div className="p-3 bg-yellow-50 rounded-md border-l-4 border-yellow-400">
              <p className="font-medium">功能介绍</p>
              <p className="text-gray-700 text-sm mt-1">识别金融文本中的关键实体，如金融产品、机构、金额、日期等。</p>
            </div>
            <div className="p-3 bg-yellow-50 rounded-md border-l-4 border-yellow-400">
              <p className="font-medium">使用场景</p>
              <p className="text-gray-700 text-sm mt-1">金融新闻分析、投资研究报告、财务报表分析、风险控制等场景。</p>
            </div>
            <div className="p-3 bg-yellow-50 rounded-md border-l-4 border-yellow-400">
              <p className="font-medium">示例输入</p>
              <p className="text-gray-700 text-sm mt-1">中国银保监会近日发布关于进一步规范商业银行互联网贷款业务的通知，要求单笔贷款金额不得超过20万元。</p>
            </div>
          </div>
        </div>
      </div>

      {/* 结果显示区域 */}
      {(error || result) && (
        <div className="mt-6">
          {error && (
            <div className="bg-red-100 border-l-4 border-red-500 text-red-700 p-4 mb-6" role="alert">
              <p className="font-bold">错误：</p>
              <p>{error}</p>
            </div>
          )}
          {result && (
            <div className="bg-green-100 border-l-4 border-green-500 text-green-700 p-4 mb-6" role="alert">
              <p className="font-bold">结果：</p>
              <pre>{result}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default FinanceNERPage;