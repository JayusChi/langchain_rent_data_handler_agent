# 基于 LangChain 的租金数据分析 Agent

这是一个面向美国租金市场分析场景的智能问答项目，提供了两套可并行使用的交互入口：

- `Streamlit` 前端工作台，适合本地交互式使用
- `FastAPI` 后端服务，适合前后端分离、自动化调用和评测

项目核心目标是把结构化租金数据分析能力与 RAG 背景知识检索能力结合起来，让用户既能查询具体租金数值、排名和趋势，也能得到原因解释、政策背景和报告化输出。

## 1. 项目能力

当前项目已经覆盖以下几类核心能力：

- 结构化租金问答：查询单月租金、月度排名、年度平均租金、州内城市排名、租金涨幅等
- 城市趋势分析：查看单个城市的历史租金走势、峰值低点、年度均值变化
- 城市对比分析：对比某个城市与美国整体的年度平均租金差异
- 数据覆盖说明：说明数据时间范围、城市覆盖数量、缺失率和口径边界
- RAG 背景问答：回答租金高低原因、城市背景、政策影响、供需关系、宏观市场因素
- 报告生成：识别“报告/研究分析/markdown/report”等意图，输出 Markdown 格式报告
- 接口化调用：通过 FastAPI 提供标准 HTTP 接口，支持健康检查、元数据查询、问答和报告生成
- 基线评测：提供零侵入离线评测脚本，用于观察成功率、来源出现率、延迟和报告路由表现

## 2. 系统架构

```mermaid
flowchart LR
    A["用户 / 调用方"] --> B["Streamlit 前端 app.py"]
    A --> C["FastAPI 服务 api.main"]
    B --> C
    C --> D["AgentService"]
    D --> E["ReactAgent"]
    E --> F["结构化分析工具集"]
    E --> G["RAG 总结工具"]
    F --> H["CSV 租金数据"]
    G --> I["Chroma 向量库"]
    I --> J["RAG 知识文档"]
    E --> K["ChatTongyi / DashScope"]
    G --> K
```

### 2.1 调用链说明

- 前端入口在 [app.py](./app.py)
- FastAPI 入口在 [api/main.py](./api/main.py)
- 业务封装在 [api/services/agent_service.py](./api/services/agent_service.py)
- Agent 组装在 [agent/react_agent.py](./agent/react_agent.py)
- 工具定义在 [agent/tools/rent_analysis_tools.py](./agent/tools/rent_analysis_tools.py)
- RAG 服务在 [rag/rag_service.py](./rag/rag_service.py)
- 模型工厂在 [model/factory.py](./model/factory.py)

### 2.2 运行模式

- `Streamlit -> FastAPI -> Agent`：默认的人机交互路径
- `脚本 / 测试 / 评测 -> FastAPI app`：自动化路径
- `ReactAgent -> 结构化工具 or RAG 工具 -> ChatTongyi`：模型推理路径

## 3. 核心技术栈

### 3.1 后端与服务层

- Python `3.11.x`
- FastAPI：HTTP API 封装、接口路由、响应模型、异常处理
- Uvicorn：本地开发服务启动
- Pydantic：接口入参与响应结构校验

### 3.2 Agent 与模型层

- LangChain `1.2.x`
- LangGraph `1.1.x`
- `create_agent`：构建普通问答 Agent 与报告 Agent
- `langchain_community.chat_models.tongyi.ChatTongyi`：接入 DashScope 聊天模型
- `langchain_community.embeddings.DashScopeEmbeddings`：接入文本向量模型

### 3.3 数据与检索层

- Pandas：CSV 读写、聚合统计、时间序列分析
- ChromaDB：本地向量库存储
- LangChain Chroma 集成：构建检索器
- Markdown 文档知识库：承载政策、宏观背景、城市背景与数据口径

### 3.4 前端与交互层

- Streamlit：前端交互工作台
- Requests：前端调用 FastAPI 服务

### 3.5 配置、日志与测试

- PyYAML：YAML 配置文件加载
- Python logging：运行日志与错误记录
- Pytest：项目结构与 API 基础测试
- 自研评测脚本：离线 baseline 评测

## 4. 当前模型与配置

当前项目已验证可用的模型配置如下：

```yaml
chat_model_name: qwen-plus
embedding_model_name: text-embedding-v4
```

配置文件位置：

- [config/rag.yml](./config/rag.yml)

说明：

- 当前这套 `LangChain ChatTongyi` 封装路径已经验证 `qwen-plus` 可正常调用
- 如果后续切换模型，建议先做最小调用验证，再跑完整评测
- 项目依赖 `DASHSCOPE_API_KEY`，未配置时模型调用会失败

## 5. 目录结构

```text
.
|-- app.py                          # Streamlit 前端入口
|-- start_dev.ps1                   # 一键启动开发环境
|-- start_fastapi.ps1               # 启动 FastAPI 服务
|-- start_streamlit.ps1             # 启动 Streamlit，并自动探测后端
|-- requirements.txt                # Python 依赖
|-- config/                         # 模型、向量库、提示词配置
|-- data/                           # 租金 CSV 数据
|-- model/                          # 模型工厂
|-- agent/                          # Agent 定义与工具
|-- rag/                            # RAG 检索与总结服务
|-- api/                            # FastAPI 接口层
|-- prompts/                        # 系统提示词与报告提示词
|-- utils/                          # 路径、配置、日志、数据预处理
|-- evaluation/                     # 评测样本、设计文档、运行脚本
|-- tests/                          # Pytest 测试
|-- chroma_db/                      # 本地向量库持久化目录
|-- download_report/                # Markdown 报告输出目录
`-- logs/                           # 日志目录
```

## 6. 数据资源与知识资源

### 6.1 结构化数据

当前项目使用的主要 CSV 数据：

- `data/American_rent_data.csv`
- `data/rent_long.csv`

结构化分析问题主要基于长表数据进行聚合、筛选和统计。

### 6.2 RAG 知识库

RAG 文档位于：

- [rag/docs](./rag/docs)

当前知识库主要包括：

- `city_background/`：重点城市背景资料
- `policy/`：租金监管与租客保护政策
- `macro/`：供需、迁移、通胀等宏观租赁市场背景
- `data_scope/`：数据口径、覆盖边界与定义说明
- `retrieval_notes/`：用户常见问题与检索补充说明

## 7. Agent 工具清单

当前普通问答与报告问答共享同一套工具能力：

- `rag_summarize`：RAG 背景检索与总结
- `monthly_rent_ranking`：指定月份城市租金排名
- `city_month_rent`：指定城市单月租金查询
- `city_rent_trend`：单个城市历史租金走势
- `city_vs_us_comparison`：城市与美国整体年度平均租金对比
- `state_avg_rent_ranking`：州级年度平均租金排名
- `state_city_rent_ranking`：州内城市年度平均租金排名
- `annual_avg_rent_ranking`：城市年度平均租金排名
- `rent_growth_ranking`：指定时间段租金涨幅排名
- `data_coverage_query`：数据覆盖范围、缺失情况和口径说明

此外，项目还定义了中间件能力：

- `monitor_tool`：监控工具调用
- `log_before_model`：模型调用前日志记录

## 8. 环境要求

- Windows + PowerShell
- Python `3.11.x`
- DashScope API Key
- 推荐使用项目根目录下的 `.venv`

## 9. 安装方式

### 9.1 创建虚拟环境

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 9.2 已有虚拟环境时

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 10. 环境变量配置

最关键的环境变量是：

```powershell
$env:DASHSCOPE_API_KEY="你的 DashScope API Key"
```

如果你需要给 Streamlit 指定后端地址，还可以设置：

```powershell
$env:RENT_ANALYSIS_API_BASE_URL="http://127.0.0.1:8000"
```

项目根目录提供了 `.env.example`，你可以复制一份：

```powershell
Copy-Item .env.example .env
```

注意：

- 当前业务代码本身没有统一显式调用 `load_dotenv()`
- 如果 IDE 没有帮你自动加载 `.env`，请优先在当前 PowerShell 会话里显式设置环境变量

## 11. 启动方式

### 11.1 推荐方式：一键启动

```powershell
.\start_dev.ps1
```

这个脚本会：

- 自动检查 FastAPI 是否已经启动
- 如未启动则自动拉起后端
- 再启动 Streamlit 前端

### 11.2 单独启动 FastAPI

```powershell
.\start_fastapi.ps1
```

或手动运行：

```powershell
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

启动后访问：

- [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### 11.3 单独启动 Streamlit

```powershell
.\start_streamlit.ps1
```

或手动运行：

```powershell
streamlit run app.py
```

### 11.4 启动注意事项

- 请在项目根目录执行启动命令
- 不要在 `api/` 子目录下直接运行 `uvicorn main:app --reload`
- 当前 `api/main.py` 使用的是 `api.xxx` 形式的绝对导入，因此正确方式是从项目根目录运行 `api.main:app`

## 12. FastAPI 接口说明

### 12.1 已提供接口

- `GET /`：返回 API 基本信息
- `GET /health`：健康检查
- `GET /metadata/overview`：获取数据概览
- `POST /chat`：普通问答，内部会自动判断是否属于报告意图
- `POST /reports`：强制走报告生成模式

### 12.2 接口分层

- `routers/`：路由定义
- `schemas/`：请求与响应模型
- `services/`：业务服务封装
- `core/`：异常、响应、配置

## 13. 前端工作台说明

Streamlit 页面做了以下事情：

- 启动时自动探测可用的 FastAPI 地址
- 通过 `/metadata/overview` 获取概览指标
- 聊天输入统一调用 `/chat`
- 如果后端识别为报告模式，则允许下载 Markdown 报告
- 页面层只负责展示，不再重复维护一套业务规则

这意味着当前项目已经基本形成了“前端展示层 / HTTP 服务层 / Agent 业务层”的职责分离结构。

## 14. 测试与评测

### 14.1 Pytest 基础测试

当前测试文件包括：

- `tests/test_project_structure.py`
- `tests/api/test_health.py`
- `tests/api/test_metadata.py`
- `tests/api/test_chat.py`
- `tests/api/test_reports.py`

运行方式：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### 14.2 离线 baseline 评测

评测相关文件位于：

- [evaluation/evaluation_design.md](./evaluation/evaluation_design.md)
- [evaluation/eval_cases.sample.jsonl](./evaluation/eval_cases.sample.jsonl)
- [evaluation/run_baseline_eval.py](./evaluation/run_baseline_eval.py)
- [evaluation/README.md](./evaluation/README.md)

运行方式：

```powershell
python evaluation\run_baseline_eval.py
```

当前第一版 baseline 可以观察：

- HTTP 状态码命中率
- 端到端延迟
- 答案中来源出现率
- 报告路由是否生效
- 报告文件是否成功生成
- 粗粒度失败信号

当前还不能精确计算：

- 真实 `Hit@k`
- 真实工具调用成功率
- 精确的 `structured / rag / hybrid` 路由正确率
- 真正的故障注入降级表现

如果后续要把评测做深，建议优先补三处埋点：

- `agent/tools/middleware.py`
- `rag/rag_service.py`
- `api/services/agent_service.py`

## 15. 配置文件说明

- `config/rag.yml`：聊天模型与嵌入模型配置
- `config/chroma.yml`：Chroma 向量库配置
- `config/prompts.yml`：提示词配置文件路径或相关配置

提示词与模型是这个项目行为差异最大的两类配置，改动后建议重新跑 baseline。

## 16. 开发建议

- 新增工具时，优先保持“单一职责 + 明确口径说明”
- 返回文本建议尽量稳定，便于前端展示和评测规则匹配
- 结构化问答尽量保留“结论 + 关键数据 + 口径说明”的输出结构
- RAG 问答尽量保留“参考来源”，便于溯源和后续评测
- 报告类输出尽量稳定使用 Markdown 标题层级
- 每次修改提示词、模型、工具行为后，建议至少跑一轮 baseline

## 17. 已知约束

- 项目当前依赖 DashScope 能力，离线状态下无法完成模型推理
- `.env` 并非在所有运行方式下都会自动加载，环境变量最好显式设置
- 第一版评测属于零侵入 baseline，结果更适合做趋势比较，不适合作为最终精确评分
- 当前通过率会受到“关键词严格匹配”影响，语义正确不一定等于评测脚本判定通过

## 18. 后续可扩展方向

- 增加更细粒度的 trace 埋点
- 将工具结果逐步结构化为 JSON
- 增强评测规则，减少“语义正确但文本不完全匹配”的误杀
- 将报告导出能力扩展为 `docx / pdf`
- 将核心工具进一步抽象为独立服务或 MCP Server

---

如果你准备继续维护这个项目，建议默认使用下面这套最小工作流：

1. 激活 `.venv`
2. 设置 `DASHSCOPE_API_KEY`
3. 运行 `.\start_dev.ps1`
4. 功能改动后运行 `pytest`
5. 重要改动后运行 `python evaluation\run_baseline_eval.py`
