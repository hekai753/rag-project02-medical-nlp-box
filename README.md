# RAG综合工具箱

一个基于RAG技术的医疗和金融智能处理工具集，提供专业的术语标准化、实体识别等NLP功能。

![RAG综合工具箱](frontend/public/images/rag-toolbox-icon.svg)

## 功能特点

### 医疗NLP功能
- **医疗术语标准化**: 将医疗术语转换为标准化的SNOMED-CT概念
- **医疗缩写展开**: 将医疗缩写扩展为完整形式
- **命名实体识别**: 识别文本中的医疗实体
- **医疗文本纠错**: 修复医疗文本中的拼写和格式问题
- **医疗文本生成**: 生成医疗笔记和报告

### 金融NLP功能
- **金融术语标准化**: 将金融术语转换为标准化金融概念
- **金融实体识别**: 识别文本中的金融实体

## 技术栈

### 后端
- **编程语言**: Python
- **Web框架**: FastAPI
- **向量数据库**: ChromaDB
- **嵌入模型**: BAAI/bge-m3
- **NLP模型**: DeepSeek等

### 前端
- **框架**: React
- **路由**: React Router
- **样式**: Tailwind CSS
- **图标**: Lucide React

## 项目结构

```
rag-project02-medical-nlp-box/
├── backend/
│   ├── data/                # 数据文件
│   ├── db/                  # 数据库文件
│   ├── services/            # 业务逻辑服务
│   ├── tools/               # 工具脚本
│   ├── utils/               # 工具函数
│   └── main.py              # 后端入口文件
├── frontend/
│   ├── public/              # 静态资源
│   ├── src/
│   │   ├── components/      # 组件
│   │   ├── config/          # 配置
│   │   ├── pages/           # 页面
│   │   └── App.js           # 前端入口文件
├── requirements_win.txt     # Windows依赖
├── setup_windows.bat        # Windows安装脚本
└── setup_finance_db.bat     # 金融数据库设置脚本
```

## 开始使用

### 安装步骤

1. **克隆仓库**

2. **运行Windows安装脚本**
   ```
   setup_windows.bat
   ```
   该脚本将:
   - 创建Python虚拟环境
   - 安装requirements_win.txt中的依赖
   - 创建必要的目录

3. **创建金融向量数据库** (可选)
   ```
   setup_finance_db.bat
   ```
   该脚本将:
   - 使用金融术语CSV文件创建金融向量数据库
   - 存储数据库在`backend/db/finance_bge_m3.db`
   - 创建名为`finance_terms`的集合

### 启动程序

1. **激活虚拟环境**
   ```
   .\venv\Scripts\activate
   ```

2. **启动后端服务器**
   ```
   python backend/main.py
   ```
   后端服务将运行在 http://localhost:8010

3. **启动前端服务** (在新终端中)
   ```
   cd frontend
   npm install  # 首次运行需要安装依赖
   npm start
   ```
   前端服务将运行在 http://localhost:3000

4. **访问应用**
   在浏览器中打开 http://localhost:3000 开始使用RAG综合工具箱

## 环境变量

您可能需要创建一个`.env`文件，包含以下变量:

```
# 可选的OpenAI API密钥(如果使用OpenAI嵌入模型)
OPENAI_API_KEY=your_key
```

## 故障排除

- 如果遇到ChromaDB问题，尝试删除`backend/db/chromadb`目录并重新创建数据库
- 确保sentence-transformers和torch已正确安装并支持CPU
- 检查数据库创建脚本和服务类之间的集合名称是否匹配

## 参与贡献

1. Fork本仓库
2. 创建您的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m '添加一些特性'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启一个Pull Request

## 许可证

本项目采用MIT许可证 - 查看LICENSE文件了解详情
