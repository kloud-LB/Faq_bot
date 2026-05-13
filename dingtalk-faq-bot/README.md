# 公司内部产品FAQ问答机器人（钉钉集成）

## 项目简介

基于钉钉机器人的内部FAQ问答系统，支持多产品线（心育、体育教育、运动、解决方案）知识库管理、向量检索问答、大模型生成回答（DeepSeek V4）、人工审核流程、文档解析导入等功能。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Python 3.11+ / FastAPI |
| 数据库 | SQLite（开发）/ PostgreSQL（生产可选） |
| ORM | SQLAlchemy |
| 向量检索 | ChromaDB + text2vec-base-chinese |
| 大模型 | DeepSeek V4 API |
| 前端 | Vue 3 + Vite + Vant UI |
| 富文本 | Quill |
| 钉钉集成 | 机器人回调 + 免登 |

## 目录结构

```
dingtalk-faq-bot/
├── app/                        # FastAPI 后端
│   ├── api/                    # 路由
│   │   ├── dingtalk/           # 钉钉机器人回调
│   │   ├── faq/                # FAQ CRUD
│   │   ├── review/             # 审核流程
│   │   ├── upload/             # 文件上传解析
│   │   ├── stats/              # 统计数据
│   │   └── auth/               # 钉钉免登
│   ├── core/                   # 配置 / 数据库 / 安全
│   ├── models/                 # SQLAlchemy 模型
│   ├── schemas/                # Pydantic 模型
│   ├── services/               # 业务逻辑
│   └── static/                 # 前端构建产物
├── frontend/                   # Vue 3 前端源码
├── data/                       # SQLite / Chroma / 上传文件
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 快速开始

### 1. 环境准备

- Python 3.11+
- Node.js 18+
- 钉钉开放平台应用（机器人 + 微应用）

### 2. 后端配置

```bash
# 克隆项目
cd dingtalk-faq-bot

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt

# 复制并编辑环境变量
cp .env.example .env
# 编辑 .env 填入真实的钉钉和 DeepSeek 配置
```

### 3. 环境变量说明

| 变量 | 说明 | 必填 |
|------|------|------|
| `DINGTALK_APP_KEY` | 钉钉应用 AppKey | 是 |
| `DINGTALK_APP_SECRET` | 钉钉应用 AppSecret | 是 |
| `DINGTALK_CORP_ID` | 钉钉企业 CorpId | 是 |
| `DINGTALK_TOKEN` | 机器人回调 Token | 是 |
| `DINGTALK_ENCODING_AES_KEY` | 消息加密 AES Key（43位） | 是 |
| `DINGTALK_ROBOT_CODE` | 机器人 Code | 否 |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | 仅生成模式 |
| `DEEPSEEK_BASE_URL` | DeepSeek API 地址 | 否 |
| `ANSWER_MODE` | retrieval / generation | 否（默认 retrieval） |
| `REQUIRE_MANUAL_REVIEW` | 是否强制人工审核 | 否（默认 false） |
| `RETRIEVAL_THRESHOLD` | 向量相似度阈值 | 否（默认 0.70） |

### 4. 启动后端

```bash
# 开发模式
python -m app.main

# 或使用 uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. 构建前端

```bash
cd frontend
npm install
npm run build      # 构建到 ../app/static/
```

构建后访问 `http://localhost:8000` 即可打开管理后台。

本地开发时可用 `npm run dev` 启动 Vite dev server（含 API 代理）。

### 6. Docker 部署（可选）

```bash
docker-compose up -d
```

## 钉钉配置指南

### 机器人配置

1. 登录 [钉钉开放平台](https://open.dingtalk.com/)
2. 创建企业内部应用 → 选择机器人
3. 配置机器人回调地址：`https://你的域名/api/dingtalk/callback`
4. 记录 AppKey / AppSecret / CorpId / Token / EncodingAESKey

### 微应用（H5后台）配置

1. 在同一应用中添加"微应用"能力
2. 应用首页地址：`https://你的域名/login`
3. 配置免登授权码

### 本地开发调试

钉钉回调需要公网可达的URL，可使用 ngrok 等内网穿透工具：

```bash
ngrok http 8000
# 将生成的 https://xxx.ngrok.io 配置为机器人回调地址
```

## 使用流程

### 提问者（销售/项目人员）

1. 在钉钉中搜索机器人名称，发起单聊或在群中@机器人
2. 首次使用选择产品线（回复数字或点击卡片按钮）
3. 直接提问，机器人返回检索结果
4. 可回复"有帮助"/"无帮助"进行反馈
5. 回复"切换类目"可重新选择产品线

### 产品经理（维护者）

1. 在钉钉工作台中打开"FAQ管理"微应用
2. 管理自己负责类目的FAQ（增删改查）
3. 审核队列中处理待审核回答
4. 上传 Word/PPT 资料自动提取文本生成候选FAQ
5. 查看统计数据，关注高频率未命中问题

### 超级管理员

- 可管理所有类目
- 在数据库中手动设置用户 role 为 `admin`
- 配置全局问答模式和审核策略

## 管理模式切换

通过 `.env` 配置文件或运行时管理接口切换：

- `ANSWER_MODE=retrieval` — 纯检索，直接返回FAQ匹配结果
- `ANSWER_MODE=generation` — 调用DeepSeek生成回答（需配置API Key）
- `REQUIRE_MANUAL_REVIEW=true` — 所有回答需产品经理审核后发送
- `REQUIRE_MANUAL_REVIEW=false` — 检索模式直达用户，生成模式仍需审核

## API 概览

| 端点 | 说明 |
|------|------|
| `GET/POST /api/dingtalk/callback` | 钉钉机器人回调（验证+接收） |
| `POST /api/dingtalk/card-callback` | 卡片按钮回调 |
| `POST /api/auth/dingtalk-login` | H5免登（auth_code换JWT） |
| `GET/POST /api/faq` | FAQ列表/新增 |
| `GET/PUT/DELETE /api/faq/{id}` | FAQ详情/编辑/删除 |
| `GET/POST /api/faq/categories` | 产品类目 |
| `GET /api/review` | 审核任务列表 |
| `POST /api/review/{id}/action` | 审核通过/拒绝 |
| `POST /api/upload/document` | 上传Word/PPT解析 |
| `GET /api/stats/overview` | 统计概览 |
| `GET /api/stats/unanswered` | 未命中问题Top N |

## 首次使用

1. 启动应用后自动创建四个产品类目：心育、体育教育、运动、解决方案
2. 在 `dingtalk_users` 表中添加你的钉钉 userId，设置 role 为 `admin`
3. 通过后台页面或 API 添加 FAQ 内容
4. 初次添加FAQ后，系统自动构建向量索引

## 注意事项

- 嵌入模型 `text2vec-base-chinese` 首次加载需下载约400MB，请耐心等待
- 向量检索使用 CPU 运行，无需 GPU
- SQLite 适合开发和轻量使用，高并发建议切换 PostgreSQL
- 所有由机器人发出的最终答案均记录在 conversation_logs 表中，包含来源追踪
- 文件上传仅支持 `.docx` 和 `.pptx` 格式
