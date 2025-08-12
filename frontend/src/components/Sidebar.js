import React from 'react';
import { Link } from 'react-router-dom';
import {
  Stethoscope,
  FileCheck,
  BookOpen,
  FileEdit,
  FileText,
  DollarSign
} from 'lucide-react';

const Sidebar = ({ width }) => {
  return (
    <div className="bg-white shadow-lg" style={{ width: `${width}px` }}>
      <div className="p-5">
        <img src="/images/rag-toolbox-icon.svg" alt="RAG综合工具箱图标" className="w-16 h-16 mx-auto mb-4" />
        <h1 className="text-xl font-bold mb-2">RAG综合工具箱</h1>
        <p className="text-sm text-gray-600 mb-4">强大的医疗和金融智能处理工具集</p>
      </div>
      <nav className="mt-5">
        <h2 className="px-3 py-2 text-xs font-semibold text-gray-500 uppercase tracking-wider border-b">医疗工具</h2>
        <Link to="/ner" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <Stethoscope className="mr-3" /> 医疗命名实体识别
        </Link>
        <Link to="/stand" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <FileCheck className="mr-3" /> 医疗术语标准化
        </Link>
        <Link to="/abbr" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <BookOpen className="mr-3" /> 医疗缩写展开
        </Link>
        <Link to="/corr" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <FileEdit className="mr-3" /> 医疗记录纠错
        </Link>        
        <Link to="/gen" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <FileText className="mr-3" /> 医疗内容生成
        </Link>

        <h2 className="px-3 py-2 text-xs font-semibold text-gray-500 uppercase tracking-wider border-b mt-6">金融工具</h2>
        <Link to="/finance-stand" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <DollarSign className="mr-3" /> 金融术语标准化
        </Link>
        <Link to="/finance-ner" className="flex items-center p-3 text-gray-700 hover:bg-gray-100">
          <DollarSign className="mr-3" /> 金融命名实体识别
        </Link>
      </nav>
    </div>
  );
};

export default Sidebar;