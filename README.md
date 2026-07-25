# 线上衣橱

基于 **FastAPI + LangChain + FAISS** 的智能衣橱管理 PWA，支持多用户、AI 穿搭推荐、天气感知、RAG 向量检索。

## 功能

- **衣物管理** — 添加/编辑/删除，品牌历史自动记录，批量导入导出
- **AI 穿搭推荐** — RAG 检索衣橱 + 时尚知识库，结合实时天气给出搭配方案
- **AI 对话** — 流式 SSE，穿搭顾问随时答疑
- **图片智能处理** — 上传自动去背景 (rembg) + 压缩 (Pillow)
- **多用户** — 独立数据隔离，管理员权限分离
- **多主题** — 4 款吉卜力风格配色，一键切换
- **天气感知** — 基于 wttr.in 免费天气 API，自动推荐适合温度的衣物
- **穿搭日历** — 记录每日穿搭计划
- **移动端 PWA** — 支持添加到手机主屏幕，像原生 App 一样使用
- **品牌历史** — 输入过的品牌自动记录，下次点击芯片填入

## 快速启动

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动（不需要 API Key 也能先管理衣物）
python wardrobe_ai.py

# 3. 浏览器访问
# 本机: http://localhost:8000
# 手机: http://你的局域网IP:8000
```

默认账号：

| 用户 | 密码 | 角色 |
|------|------|------|
| `admin` | `admin123` | 管理员（可配置 AI） |
| `user` | `123456` | 普通用户 |

**首次使用**：登录后点「设置」→ 填写 API Key（支持 OpenAI / DeepSeek / 千问等兼容接口）即可使用 AI 功能。

## 技术栈

| 层 | 技术 |
|----|------|
| Web 框架 | FastAPI + Uvicorn |
| 模板渲染 | Jinja2 |
| 数据库 | SQLite（6 张表，自动迁移） |
| 向量检索 | FAISS + text-embedding-3-small |
| AI 对话 | LangChain + OpenAI 兼容 API |
| 图片处理 | rembg (去背景) + Pillow (压缩) |
| 安全 | PBKDF2 密码哈希、角色鉴权、请求限流 |
| 前端 | 原生 JS + CSS（Mobile-First + PWA） |

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/login` | 登录 |
| POST | `/api/register` | 注册 |
| GET | `/api/items` | 获取衣橱（支持 category/season 筛选） |
| POST | `/api/items` | 添加衣物 |
| PUT | `/api/items/{id}` | 编辑衣物 |
| DELETE | `/api/items/{id}` | 删除衣物 |
| GET | `/api/items/search?q=` | 搜索衣物 |
| POST | `/api/items/batch-delete` | 批量删除 |
| POST | `/api/upload` | 上传图片 |
| GET | `/api/favorites` | 收藏列表 |
| POST | `/api/favorites/toggle/{id}` | 切换收藏 |
| GET | `/api/brands` | 品牌历史 |
| GET | `/api/stats` | 衣橱统计（含最常穿单品） |
| POST | `/api/outfit` | AI 穿搭建议（可带天气） |
| POST | `/api/chat` | AI 问答 |
| POST | `/api/chat/stream` | AI 流式问答 (SSE) |
| GET | `/api/weather?city=` | 实时天气（wttr.in） |
| GET | `/api/themes` | 主题列表 |
| POST | `/api/theme` | 切换主题 |
| GET/POST | `/api/config` | AI 配置（管理员） |
| GET/POST | `/api/export` / `/api/import` | 数据导入导出 |

## 目录结构

```
├── wardrobe_ai.py          # 主程序（单文件后端）
├── templates/              # Jinja2 模板
│   ├── login.html
│   └── index.html
├── static/                 # CSS / JS / PWA Manifest
│   ├── main.css
│   ├── main.js
│   ├── manifest.json
│   └── service-worker.js
├── requirements.txt        # Python 依赖
├── uploads/                # 用户上传图片
└── faiss_index/            # 向量检索索引
```

## 许可证

MIT License
