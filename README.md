# AI 企业知识助手

这是一个面向北京国企 / 事业单位 AI 应用开发岗位准备的个人实践项目。

第 1 周目标是跑通：

```text
浏览器输入 → FastAPI 接口 → 大模型 / Mock 客户端 → 流式返回 → 前端展示
```

> 说明：当前项目为个人技术实践 Demo。公开资料、模拟数据和演示结果不代表任何真实单位或真实业务系统。

## 已实现功能

- FastAPI 服务与健康检查；
- 普通对话接口 `POST /api/chat`；
- SSE 流式对话接口 `POST /api/chat/stream`；
- 多轮对话消息结构；
- 系统提示词约束；
- Mock 模式，无需真实 API Key 即可联调；
- 模型鉴权、限流、超时、连接失败和接口错误提示；
- 前端聊天页面、流式渲染、加载态、错误态；
- 基础日志、会话 ID、耗时和 Token 字段；
- pytest 冒烟测试。

## 目录结构

```text
ai-enterprise-assistant/
├── .env.example          # 环境变量模板，复制为 .env 后使用
├── .gitignore
├── requirements.txt
├── pytest.ini
├── README.md
├── src/
│   ├── config.py         # 配置读取
│   ├── logging_config.py # 日志配置
│   ├── schemas.py        # 请求/响应模型
│   ├── llm_client.py    # 大模型客户端与 Mock
│   └── main.py           # FastAPI 入口
├── web/
│   ├── index.html        # 聊天页面
│   └── app.js            # 前端流式请求
├── data/
│   ├── public_docs/      # 后续放公开资料
│   ├── mock_data/        # 后续放模拟业务数据
│   └── eval_questions/   # 后续放评测问题
├── docs/                 # 架构图、接口文档、方案文档
└── tests/
    └── test_health.py
```

## 快速开始

### 1. 创建虚拟环境

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

默认 `LLM_MOCK_MODE=true`，可以先不配置真实 Key。

如果要接入真实模型，填写：

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.example.com/v1
LLM_MODEL=your_model_name
LLM_MOCK_MODE=false
```

### 4. 启动服务

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

打开：

- 聊天页面：http://127.0.0.1:8000/web/index.html
- Swagger 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/health

### 5. 运行测试

```bash
pytest
```

## 接口示例

### 普通对话

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "你好"}],
    "stream": false
  }'
```

### 流式对话

```bash
curl -N -X POST http://127.0.0.1:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "你好"}],
    "stream": true
  }'
```

## 第 1 周验收清单

- [ ] 项目可安装依赖并启动；
- [ ] `/health` 返回 `status=ok`；
- [ ] Mock 模式下普通对话和流式对话均可运行；
- [ ] 配置真实模型后可切换为真实调用；
- [ ] API Key 不写入代码，也不提交到 Git；
- [ ] 前端能逐段显示回答，并处理加载和错误状态；
- [ ] 日志能记录会话、耗时和成功/失败情况；
- [ ] `pytest` 全部通过；
- [ ] README 能让其他人按步骤运行。

## 后续路线

1. 第 2 周：FastAPI 后端工程化、会话存储、异常分层、接口文档；
2. 第 3–4 周：文档解析、切片、Embedding、向量库和 RAG 问答；
3. 第 5–6 周：前端知识库管理、权限、审计和反馈；
4. 第 7–8 周：Agent 工具调用、模拟 OA/工单/审批流程；
5. 第 9–10 周：评测、成本、Docker 部署和作品集包装。
