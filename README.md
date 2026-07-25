# 线上衣橱

基于 FastAPI + LangChain 的智能衣橱管理 PWA，支持多用户、AI 穿搭建议、RAG 向量检索。

## 功能

- 衣物 CRUD + 品牌历史记录
- AI 穿搭建议（基于衣橱清单 + 时尚知识库）
- AI 对话（流式 SSE）
- 收藏夹
- 多用户（独立数据隔离）
- 多主题切换
- 移动端 PWA（支持添加到主屏幕）
- 批量管理 / 导入导出

## 快速启动

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key（在页面设置中配，或用环境变量）
export OPENAI_API_KEY=sk-xxx

# 3. 启动
python wardrobe_ai.py
```

访问 `http://localhost:8000`，默认账号 `admin` / `admin123`。

## 目录结构

```
├── wardrobe_ai.py      # 主程序
├── templates/          # Jinja2 模板
├── static/             # CSS / JS / PWA manifest
├── uploads/            # 用户上传图片
├── faiss_index/        # 向量检索索引
├── wardrobe.db         # SQLite 数据库
└── requirements.txt    # Python 依赖
```

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | FastAPI + SQLite + Jinja2 |
| AI | LangChain + OpenAI API |
| RAG | FAISS + text-embedding-3-small |
| 前端 | 原生 JS + CSS（Mobile-First） |
| 部署 | Docker（待提供） |
