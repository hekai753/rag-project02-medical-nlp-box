import React, { useState } from 'react';
import { Send, Database, BarChart } from 'lucide-react';

const Text2SQLPage = () => {
  const [question, setQuestion] = useState('');
  const [expectedSql, setExpectedSql] = useState('');
  const [result, setResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;

    setIsLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch('http://localhost:8010/api/text2sql', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          question: question,
          expected_sql: expectedSql || null
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setResult(data.data);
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
      <div className="mt-6 p-4 bg-blue-50 rounded-lg">
        <h3 className="text-lg font-semibold mb-3 flex items-center">
          <BarChart className="mr-2" /> 评估结果
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <p className="font-medium">问题:</p>
            <p className="text-gray-700">{evaluation.question}</p>
          </div>
          <div>
            <p className="font-medium">可执行性:</p>
            <p className={evaluation.is_executable ? "text-green-600" : "text-red-600"}>
              {evaluation.is_executable ? "✓ 可执行" : "✗ 不可执行"}
            </p>
          </div>
          {evaluation.accuracy_score !== null && (
            <div>
              <p className="font-medium">准确度评分:</p>
              <p className="text-gray-700">{evaluation.accuracy_score}</p>
            </div>
          )}
          <div>
            <p className="font-medium">反馈:</p>
            <p className="text-gray-700">{evaluation.feedback}</p>
          </div>
        </div>
        {evaluation.execution_result && (
          <div className="mt-4">
            <p className="font-medium">执行结果:</p>
            <div className="overflow-x-auto">
              <table className="min-w-full bg-white border border-gray-200">
                <thead>
                  <tr>
                    {evaluation.execution_result.columns.map((col, index) => (
                      <th key={index} className="py-2 px-4 bg-gray-100 border-b">{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {evaluation.execution_result.data.map((row, rowIndex) => (
                    <tr key={rowIndex} className={rowIndex % 2 === 0 ? 'bg-gray-50' : ''}>
                      {evaluation.execution_result.columns.map((col, colIndex) => (
                        <td key={colIndex} className="py-2 px-4 border-b">{row[col]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-2 text-sm text-gray-600">
              共 {evaluation.execution_result.row_count} 行结果
            </p>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <h1 className="text-2xl font-bold mb-2 flex items-center">
          <Database className="mr-2" /> 自然语言转SQL
        </h1>
        <p className="text-gray-600 mb-6">
          将自然语言问题转换为SQL查询语句，并提供执行和评估功能
        </p>

        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label htmlFor="question" className="block text-sm font-medium text-gray-700 mb-1">
              自然语言问题
            </label>
            <textarea
              id="question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              rows="3"
              placeholder="例如：列出所有演员的名字和姓氏"
              required
            />
          </div>

          <div className="mb-4">
            <label htmlFor="expectedSql" className="block text-sm font-medium text-gray-700 mb-1">
              期望的SQL语句（可选，用于评估）
            </label>
            <textarea
              id="expectedSql"
              value={expectedSql}
              onChange={(e) => setExpectedSql(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              rows="2"
              placeholder="例如：SELECT first_name, last_name FROM actor;"
            />
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <Send className="mr-2" />
            {isLoading ? '处理中...' : '转换为SQL'}
          </button>
        </form>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-6">
          <p className="text-red-700">{error}</p>
        </div>
      )}

      {result && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-4">处理结果</h2>
          
          <div className="mb-6">
            <h3 className="text-lg font-medium mb-2">生成的SQL语句:</h3>
            <pre className="bg-gray-100 p-4 rounded-md overflow-x-auto">
              {result.generated_sql}
            </pre>
          </div>

          {renderEvaluation(result.evaluation)}
        </div>
      )}
    </div>
  );
};

export default Text2SQLPage;
