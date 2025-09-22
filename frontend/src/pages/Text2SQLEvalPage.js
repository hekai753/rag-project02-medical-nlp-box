import React, { useState } from 'react';
import { Send, Database, BarChart, FileText, Download } from 'lucide-react';

const Text2SQLEvalPage = () => {
  const [questions, setQuestions] = useState([
    { id: 1, question: '', expectedSql: '' }
  ]);
  const [results, setResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);

  const addQuestion = () => {
    setQuestions([
      ...questions,
      { id: questions.length + 1, question: '', expectedSql: '' }
    ]);
  };

  const removeQuestion = (id) => {
    if (questions.length > 1) {
      setQuestions(questions.filter(q => q.id !== id));
    }
  };

  const updateQuestion = (id, field, value) => {
    setQuestions(questions.map(q => 
      q.id === id ? { ...q, [field]: value } : q
    ));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    // 检查是否有问题
    const validQuestions = questions.filter(q => q.question.trim() !== '');
    if (validQuestions.length === 0) {
      setError('请至少输入一个问题');
      return;
    }

    setIsLoading(true);
    setError(null);
    setResults([]);
    setSummary(null);

    try {
      const resultsData = [];
      let executableCount = 0;
      let totalAccuracy = 0;
      let accuracyCount = 0;

      for (const q of validQuestions) {
        const response = await fetch('http://localhost:8010/api/text2sql', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            question: q.question,
            expected_sql: q.expectedSql || null
          }),
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        resultsData.push({
          ...data.data,
          id: q.id
        });

        // 统计信息
        if (data.data.evaluation.is_executable) {
          executableCount++;
        }
        
        if (data.data.evaluation.accuracy_score !== null) {
          totalAccuracy += data.data.evaluation.accuracy_score;
          accuracyCount++;
        }
      }

      setResults(resultsData);
      
      // 计算汇总信息
      const summaryData = {
        total: validQuestions.length,
        executable: executableCount,
        executableRate: (executableCount / validQuestions.length * 100).toFixed(1),
        averageAccuracy: accuracyCount > 0 ? (totalAccuracy / accuracyCount).toFixed(2) : 'N/A'
      };
      
      setSummary(summaryData);
    } catch (err) {
      setError('处理请求时发生错误: ' + err.message);
      console.error('Error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const renderEvaluation = (evaluation) => {
    if (!evaluation) return null;

    return (
      <div className="mt-4 p-4 bg-blue-50 rounded-lg">
        <h4 className="font-medium mb-2 flex items-center">
          <BarChart className="mr-2" size={16} /> 评估详情
        </h4>
        <div className="grid grid-cols-2 gap-2 text-sm">
          <div>
            <span className="font-medium">可执行性:</span>
            <span className={evaluation.is_executable ? "text-green-600 ml-2" : "text-red-600 ml-2"}>
              {evaluation.is_executable ? "✓ 可执行" : "✗ 不可执行"}
            </span>
          </div>
          {evaluation.accuracy_score !== null && (
            <div>
              <span className="font-medium">准确度:</span>
              <span className="ml-2">{evaluation.accuracy_score}</span>
            </div>
          )}
          <div className="col-span-2">
            <span className="font-medium">反馈:</span>
            <span className="ml-2">{evaluation.feedback}</span>
          </div>
        </div>
        {evaluation.execution_result && (
          <div className="mt-3">
            <p className="font-medium text-sm">执行结果 ({evaluation.execution_result.row_count} 行):</p>
            <div className="text-xs bg-white p-2 rounded mt-1 max-h-20 overflow-y-auto">
              {evaluation.execution_result.data.slice(0, 3).map((row, idx) => (
                <div key={idx} className="truncate">
                  {Object.values(row).join(', ')}
                </div>
              ))}
              {evaluation.execution_result.data.length > 3 && (
                <div>... 还有 {evaluation.execution_result.data.length - 3} 行</div>
              )}
            </div>
          </div>
        )}
      </div>
    );
  };

  // 导出评估结果为JSON文件
  const exportResults = () => {
    if (!results.length) return;
    
    const exportData = {
      timestamp: new Date().toISOString(),
      summary: summary,
      results: results.map(result => ({
        id: result.id,
        question: result.question,
        generated_sql: result.generated_sql,
        evaluation: result.evaluation
      }))
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `text2sql_evaluation_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  // 导出问题列表为JSON文件
  const exportQuestions = () => {
    const exportData = {
      timestamp: new Date().toISOString(),
      questions: questions
    };
    
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `text2sql_questions_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  // 导入问题列表
  const importQuestions = (event) => {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const data = JSON.parse(e.target.result);
        if (data.questions && Array.isArray(data.questions)) {
          setQuestions(data.questions);
        } else {
          setError('导入文件格式不正确');
        }
      } catch (err) {
        setError('导入文件解析失败: ' + err.message);
      }
    };
    reader.readAsText(file);
    // 重置文件输入
    event.target.value = '';
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <h1 className="text-2xl font-bold mb-2 flex items-center">
          <BarChart className="mr-2" /> Text2SQL 评估工具
        </h1>
        <p className="text-gray-600 mb-6">
          批量测试自然语言转SQL功能，并评估生成结果的准确性和可执行性
        </p>

        <form onSubmit={handleSubmit}>
          <div className="mb-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-lg font-semibold">测试问题列表</h2>
              <div className="flex space-x-2">
                <button
                  type="button"
                  onClick={exportQuestions}
                  className="flex items-center px-3 py-1 bg-blue-600 text-white rounded-md hover:bg-blue-700 text-sm"
                >
                  <Download className="mr-1" size={16} /> 导出
                </button>
                <label className="flex items-center px-3 py-1 bg-green-600 text-white rounded-md hover:bg-green-700 text-sm cursor-pointer">
                  <Download className="mr-1" size={16} /> 导入
                  <input 
                    type="file" 
                    accept=".json" 
                    onChange={importQuestions} 
                    className="hidden" 
                  />
                </label>
                <button
                  type="button"
                  onClick={addQuestion}
                  className="px-3 py-1 bg-green-600 text-white rounded-md hover:bg-green-700 text-sm"
                >
                  添加问题
                </button>
              </div>
            </div>
            
            {questions.map((q, index) => (
              <div key={q.id} className="mb-4 p-4 border border-gray-200 rounded-lg">
                <div className="flex justify-between items-center mb-2">
                  <h3 className="font-medium">问题 {index + 1}</h3>
                  {questions.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeQuestion(q.id)}
                      className="text-red-600 hover:text-red-800 text-sm"
                    >
                      删除
                    </button>
                  )}
                </div>
                <div className="mb-3">
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    自然语言问题
                  </label>
                  <textarea
                    value={q.question}
                    onChange={(e) => updateQuestion(q.id, 'question', e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows="2"
                    placeholder="例如：列出所有演员的名字和姓氏"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    期望的SQL语句（可选）
                  </label>
                  <textarea
                    value={q.expectedSql}
                    onChange={(e) => updateQuestion(q.id, 'expectedSql', e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows="2"
                    placeholder="例如：SELECT first_name, last_name FROM actor;"
                  />
                </div>
              </div>
            ))}
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <Send className="mr-2" />
            {isLoading ? '评估中...' : '开始评估'}
          </button>
        </form>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-6">
          <p className="text-red-700">{error}</p>
        </div>
      )}

      {summary && (
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold mb-4 flex items-center">
              <BarChart className="mr-2" /> 评估汇总
            </h2>
            <button
              onClick={exportResults}
              className="flex items-center px-3 py-1 bg-blue-600 text-white rounded-md hover:bg-blue-700 text-sm"
            >
              <Download className="mr-1" size={16} /> 导出结果
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-blue-50 p-4 rounded-lg">
              <p className="text-sm text-gray-600">总问题数</p>
              <p className="text-2xl font-bold">{summary.total}</p>
            </div>
            <div className="bg-green-50 p-4 rounded-lg">
              <p className="text-sm text-gray-600">可执行率</p>
              <p className="text-2xl font-bold">{summary.executableRate}%</p>
            </div>
            <div className="bg-purple-50 p-4 rounded-lg">
              <p className="text-sm text-gray-600">平均准确度</p>
              <p className="text-2xl font-bold">{summary.averageAccuracy}</p>
            </div>
          </div>
        </div>
      )}

      {results.length > 0 && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center">
            <FileText className="mr-2" /> 详细结果
          </h2>
          <div className="space-y-6">
            {results.map((result) => (
              <div key={result.id} className="border border-gray-200 rounded-lg p-4">
                <div className="mb-3">
                  <p className="font-medium">问题:</p>
                  <p className="text-gray-700">{result.question}</p>
                </div>
                <div className="mb-3">
                  <p className="font-medium">生成的SQL:</p>
                  <pre className="bg-gray-100 p-3 rounded-md text-sm overflow-x-auto">
                    {result.generated_sql}
                  </pre>
                </div>
                {renderEvaluation(result.evaluation)}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default Text2SQLEvalPage;