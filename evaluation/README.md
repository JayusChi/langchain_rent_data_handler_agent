# 第一版离线评测说明

## 1. 这套评测是什么

这是当前项目的第一版离线评测方案，特点是：

- 不改你现有业务代码
- 只新增评测脚本和结果产物
- 直接复用 FastAPI app 在本地进程内执行
- 先产出一版 baseline，帮助你快速看到系统现在的整体表现

这版评测适合解决的问题：

- 现在的接口大致稳不稳定
- 哪几类问题更容易失败
- 端到端延迟大致处于什么水平
- RAG / 混合 / 报告类回答里是否经常给出“参考来源”
- 报告类问题是否能被路由成报告模式

这版评测暂时还不能精确解决的问题：

- 真实检索命中率 Hit@k
- 真实工具调用成功率
- 精确路由正确率
- 真正的故障注入评测

原因不是脚本能力不够，而是当前业务代码还没有输出足够的 trace。

## 2. 目录说明

- `evaluation/evaluation_design.md`
  评测设计文档，解释字段、指标和后续扩展方向。
- `evaluation/eval_cases.sample.jsonl`
  第一版样例集。
- `evaluation/run_baseline_eval.py`
  第一版零侵入离线评测脚本。
- `evaluation/results/`
  每次执行后生成的结果目录。

## 3. 运行前准备

### 3.1 激活虚拟环境

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3.2 确认模型密钥已经配置

当前项目依赖 DashScope / 通义千问能力，执行真实评测前请确认：

```powershell
$env:DASHSCOPE_API_KEY="你的 Key"
```

如果你已经在当前 PowerShell 会话中设置过，可以不用重复设置。

## 4. 怎么运行

### 4.1 运行完整第一版样例集

```powershell
python evaluation\run_baseline_eval.py
```

### 4.2 只跑部分类型

例如只跑结构化问答和 RAG：

```powershell
python evaluation\run_baseline_eval.py --include-categories structured_qa rag_qa
```

### 4.3 只跑指定样本

```powershell
python evaluation\run_baseline_eval.py --case-ids rag_001 hybrid_001
```

### 4.4 快速 smoke test

```powershell
python evaluation\run_baseline_eval.py --max-cases 3
```

### 4.5 报告类样本强制走 `/reports`

默认情况下，`report_qa` 会走 `/chat`，这样可以顺便观察报告关键词路由是否生效。  
如果你想强制报告样本走 `/reports`，可以加上：

```powershell
python evaluation\run_baseline_eval.py --force-reports-endpoint
```

### 4.6 保留完整 Agent 日志

默认情况下，评测脚本会压低控制台中的业务 INFO 日志，避免输出过于嘈杂。  
如果你想保留原始 Agent 日志，可以加上：

```powershell
python evaluation\run_baseline_eval.py --verbose-agent-logs
```

## 5. 结果文件怎么看

每次执行都会在 `evaluation/results/` 下生成三类文件：

- `baseline_eval_results_时间戳.jsonl`
  每条样本的详细执行结果。
- `baseline_eval_summary_时间戳.json`
  机器可读的汇总结果。
- `baseline_eval_summary_时间戳.md`
  人更容易直接阅读的中文汇总。

## 6. 第一版脚本会评什么

第一版会做这些判断：

- 状态码是否符合预期
- 状态码命中率、实际 200 响应率
- 答案是否包含 `must_include`
- 答案是否命中了 `must_not_include`
- 报告类问题是否被识别成报告模式
- 报告文件是否成功保存
- 回答中是否包含“参考来源”
- 回答中是否出现明显失败信号
- 端到端延迟是否超过预算

## 7. 为什么有些样本会被跳过

样例集中有一些 `fault_injection` 样本带有：

```json
"requires_instrumentation": true
```

这表示这些样本依赖：

- 真正的故障注入
- 或业务代码增加额外 trace / debug 输出

例如：

- RAG 强制返回空结果
- 指定工具强制抛异常
- 强制模拟报告保存失败

第一版零侵入方案不会伪造这些故障，所以会诚实跳过它们。

## 8. 如何理解第一版结果

建议把第一版结果理解为“系统 baseline”：

- 它很适合发现明显问题
- 它很适合比较改动前后的整体变化
- 它不适合作为最终精确评测结论

如果你下一步想补齐更精确的能力，建议加三类轻量埋点：

1. `agent/tools/middleware.py`
   记录工具名、参数、耗时、成功与失败
2. `rag/rag_service.py`
   记录 top-k 检索来源
3. `api/services/agent_service.py`
   汇总 trace，统一输出

## 9. 推荐使用节奏

建议后续按这个节奏使用：

1. 每次做完一轮 Agent 或 Prompt 改动，先跑一遍第一版 baseline。
2. 如果整体通过率、延迟或来源出现率明显下降，先回滚或定位问题。
3. 等你准备做更严谨的检索命中率、工具成功率和故障降级时，再补第二版埋点评测。
