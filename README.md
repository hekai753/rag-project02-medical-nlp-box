# 医疗网站项目

一个使用 Next.js 和 Tailwind CSS 构建的现代化、响应式医疗网站，提供全面的医疗服务平台。 
<a href="https://u.geekbang.org/subject/airag/1009927"> 极客时间RAG进阶训练营</a>

学习链接： https://u.geekbang.org/subject/airag/1009927 



![医疗网站首页](frontend/public/images/medical-page.png)


## 功能特点



## 技术栈

- **前端框架**: Next.js
- **样式**: Tailwind CSS
- **图标**: Heroicons
- **动画**: Framer Motion
- **状态管理**: React Context
- **表单处理**: React Hook Form
- **API 集成**: RESTful APIs

## 开始使用

1. 克隆仓库
2. 安装依赖：
   ```bash
   npm install
   ```
3. 运行开发服务器：
   ```bash
   npm start
   ```
4. 在浏览器中打开 [http://localhost:3000](http://localhost:3000)

## 项目结构

```
medical-website/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   └── globals.css
├── components/
│   ├── layout/
│   │   ├── Header.tsx
│   │   ├── Footer.tsx
│   │   └── Navigation.tsx
│   ├── home/
│   │   ├── HeroSection.tsx
│   │   ├── ServiceCategories.tsx
│   │   ├── FeaturedServices.tsx
│   │   ├── WhyChooseUs.tsx
│   │   ├── DoctorProfiles.tsx
│   │   ├── Testimonials.tsx
│   │   └── NewsSection.tsx
│   └── ui/
│       ├── Button.tsx
│       ├── Card.tsx
│       └── Icons.tsx
├── public/
│   └── images/
├── styles/
│   └── globals.css
└── package.json
```

## 参与贡献

1. Fork 本仓库
2. 创建您的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m '添加一些特性'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启一个 Pull Request

## 许可证

本项目采用 MIT 许可证 - 查看 LICENSE 文件了解详情

# Medical NLP Box - ChromaDB Version for Windows

This is a Windows-compatible version of the Medical NLP Box project, using ChromaDB instead of Milvus for vector storage.

## Features

- **Medical Abbreviation Expansion**: Expand medical abbreviations to their full forms
- **Medical Term Standardization**: Convert medical terms to standardized SNOMED-CT concepts
- **Named Entity Recognition**: Identify medical entities in text
- **Medical Text Correction**: Fix spelling and formatting issues in medical text
- **Medical Text Generation**: Generate medical notes and reports

## Setup Instructions for Windows

1. **Run the setup script**

   ```
   setup_windows.bat
   ```

   This will:
   - Create a Python virtual environment
   - Install dependencies from requirements_win.txt
   - Create necessary directories

2. **Activate the virtual environment**

   ```
   .\venv\Scripts\activate
   ```

3. **Create the vector database**

   ```
   python backend/tools/create_chromadb.py
   ```

4. **Start the backend server**

   ```
   python backend/main.py
   ```

5. **Start the frontend (in another terminal)**

   ```
   cd frontend
   npm install
   npm start
   ```

## Environment Variables

You may need to create a `.env` file with the following variables:

```
# Optional OpenAI API key (if using OpenAI embeddings)
OPENAI_API_KEY=your_key
```

## Troubleshooting

- If you encounter issues with ChromaDB, try deleting the `backend/db/chromadb` directory and recreating the database
- Make sure sentence-transformers and torch are properly installed with CPU support
- Check that the collection names match between the database creation script and the service classes
