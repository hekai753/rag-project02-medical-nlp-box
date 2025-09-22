import React, { useState } from 'react';
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import NERPage from './pages/NERPage';
import StdPage from './pages/StdPage';
import CorrPage from './pages/CorrPage';
import AbbrPage from './pages/AbbrPage';
import GenPage from './pages/GenPage';
import FinanceStdPage from './pages/FinanceStdPage';
import FinanceNERPage from './pages/FinanceNERPage';
import Text2SQLPage from './pages/Text2SQLPage';
import Text2SQLEvalPage from './pages/Text2SQLEvalPage'; // 添加这一行

const WelcomePage = () => {
  return (
    <div className="flex flex-col items-center justify-center h-full p-8">
      <img src="/images/rag-toolbox-icon.svg" alt="RAG综合工具箱" className="w-32 h-32 mx-auto mb-8" />
      <h1 className="text-3xl font-bold text-gray-800 mb-4">欢迎使用RAG综合工具箱</h1>
      <p className="text-xl text-gray-600 mb-6 text-center max-w-2xl">
        强大的医疗和金融智能处理工具集，利用先进的RAG技术提供精准的术语标准化、实体识别等功能
      </p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 w-full max-w-4xl">
        <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-blue-500">
          <h3 className="text-xl font-semibold mb-2 text-gray-800">医疗工具箱</h3>
          <p className="text-gray-600">提供医疗术语标准化、命名实体识别、缩写展开等专业医疗文本处理功能</p>
        </div>
        <div className="bg-white p-6 rounded-lg shadow-md border-l-4 border-yellow-500">
          <h3 className="text-xl font-semibold mb-2 text-gray-800">金融工具箱</h3>
          <p className="text-gray-600">提供金融术语标准化、命名实体识别等专业金融文本处理功能</p>
        </div>
      </div>
    </div>
  );
};

const App = () => {
  const [sidebarWidth, setSidebarWidth] = useState(250);

  const handleResize = (e) => {
    setSidebarWidth(e.clientX);
  };

  return (
    <Router>
      <div className="flex h-screen bg-gray-100">
        <Sidebar width={sidebarWidth} />
        <div
          className="w-1 cursor-col-resize bg-gray-300 hover:bg-blue-500"
          onMouseDown={() => {
            document.addEventListener('mousemove', handleResize);
            document.addEventListener('mouseup', () => {
              document.removeEventListener('mousemove', handleResize);
            });
          }}
        />
        <main className="flex-1 overflow-y-auto p-5">
          <Routes>
            <Route path="/" element={<WelcomePage />} />
            <Route path="/ner" element={<NERPage />} />
            <Route path="/stand" element={<StdPage />} />
            <Route path="/corr" element={<CorrPage />} />
            <Route path="/abbr" element={<AbbrPage />} />
            <Route path="/gen" element={<GenPage />} />
            <Route path="/finance-stand" element={<FinanceStdPage />} />
            <Route path="/finance-ner" element={<FinanceNERPage />} />
            <Route path="/text2sql" element={<Text2SQLPage />} />
            <Route path="/text2sql-eval" element={<Text2SQLEvalPage />} /> {/* 添加这一行 */}
          </Routes>
        </main>
      </div>
    </Router>
  );
};

export default App;