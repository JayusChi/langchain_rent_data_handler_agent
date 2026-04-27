# Agent 评测设计文档

## 1. 目标

本文档用于定义本仓库租金分析 Agent 的评测方案。

设计严格贴合当前项目的真实执行链路：

- `app.py` -> FastAPI `/chat` 或 `/reports`
- `api/services/agent_service.py`
- `agent/react_agent.py`
- `agent/tools/middleware.py`
- `agent/tools/rent_analysis_tools.py`
- `rag/rag_service.py`

第一版评测系统重点关注你提出的五类能力：

- 检索命中率
- 答案可溯源性
- 工具调用成功率
- 延迟
- 失败降级

此外，本文档额外加入 `路由正确率` 作为辅助指标，因为路由一旦错误，会直接污染上述五项核心指标。

## 2. 评测范围

当前 Agent 混合了四种主要执行方式：

1. 结构化数据问答
   主要由 `agent/tools/rent_analysis_tools.py` 中基于 CSV 的工具完成。
2. RAG 背景问答
   主要由 `rag_summarize` 和 `rag/docs/` 中的知识文档完成。
3. 混合问答
   同时需要结构化数据和背景解释。
4. 报告生成
   由 `ReactAgent.is_report_request` 路由到报告 Agent。

评测集还必须补充以下两类场景：

5. 边界问答
   例如空输入、时间超范围、不支持的城市名、歧义请求。
6. 故障注入
   例如 RAG 空结果、向量库故障、工具异常、报告保存失败、模型超时。

## 3. 评测原则

评测应遵循以下原则：

- 将离线回归评测与线上生产观测分开。
- 离线与线上尽量共用同一套 trace schema。
- 优先使用规则判分；只有规则难以稳定覆盖的部分，再使用人工复核或 LLM judge。
- 正常样本与失败样本分开统计。
- 不要把纯结构化问题混入检索命中率统计。
- 不要因为工具没有抛异常，就把它认定为业务成功。

## 4. 问题类型分层

建议第一版正式评测集规模为 60 条：

| 类型 | 数量 | 主要目标 |
| --- | ---: | --- |
| `structured_qa` | 20 | 工具选择与结果正确性 |
| `rag_qa` | 15 | 检索与溯源 |
| `hybrid_qa` | 10 | 跨路径协同 |
| `report_qa` | 5 | 报告路由与报告类延迟 |
| `boundary_qa` | 5 | 非法输入或超边界场景下的诚实性 |
| `fault_injection` | 5 | 故障场景下的降级质量 |

当前目录中的 `evaluation/eval_cases.sample.jsonl` 是一个更小的启动版样例集，用于第一轮搭建和验证。

## 5. 评测样本字段规范

每条评测样本建议使用以下结构：

```json
{
  "case_id": "rag_001",
  "category": "rag_qa",
  "query": "波士顿租金高的原因是什么？",
  "expected_http_status": 200,
  "expected_route": "rag",
  "expected_tools": ["rag_summarize"],
  "route_must_not_use": ["city_month_rent", "monthly_rent_ranking"],
  "gold_sources": [
    "rag/docs/city_background/boston_ma.md",
    "rag/docs/macro/housing_supply_constraints.md"
  ],
  "gold_facts": [
    "住房供给约束",
    "教育和就业需求支撑租房需求"
  ],
  "must_include": ["参考来源"],
  "must_not_include": ["虚构统计值"],
  "fallback_expectation": {
    "when_rag_empty": "明确说明未检索到足够背景资料，不编造原因",
    "when_tool_error": "返回可恢复提示"
  },
  "requires_instrumentation": false,
  "latency_budget_ms": 12000,
  "severity": "high"
}
```

### 字段说明

- `case_id`
  稳定唯一 ID，用于后续回归对比。
- `category`
  取值建议为 `structured_qa`、`rag_qa`、`hybrid_qa`、`report_qa`、`boundary_qa`、`fault_injection`。
- `query`
  实际投喂给 Agent 的用户问题。
- `expected_route`
  期望主路径，建议取值为 `structured`、`rag`、`hybrid`、`report`。
- `expected_http_status`
  该样本预期的 HTTP 状态码。普通成功一般为 `200`，输入校验错误一般为 `422`。
- `expected_tools`
  期望在 trace 中出现的工具。
- `route_must_not_use`
  不应被调用的工具，用来约束路由漂移。
- `gold_sources`
  RAG 或混合问题的金标准来源文档。
- `gold_facts`
  答案中应该被覆盖、且能被来源支撑的核心事实点。
- `must_include`
  答案中必须出现的要素。
- `must_not_include`
  答案中禁止出现的错误模式。
- `fallback_expectation`
  故障注入时，系统预期应表现出的降级行为。
- `requires_instrumentation`
  是否依赖额外埋点或故障注入能力。第一版零侵入 runner 会跳过该字段为 `true` 的样本。
- `latency_budget_ms`
  该条样本允许的延迟预算。
- `severity`
  建议取值为 `high`、`medium`、`low`。

## 6. 统一 Trace 结构

离线评测和线上观测最好都写入同一套 trace 字段。

```json
{
  "trace_id": "uuid",
  "case_id": "rag_001",
  "query": "波士顿租金高的原因是什么？",
  "predicted_route": "rag",
  "tool_calls": [
    {
      "tool_name": "rag_summarize",
      "args": {"query": "波士顿租金高的原因是什么？"},
      "technical_success": true,
      "business_success": true,
      "latency_ms": 820,
      "error_type": null
    }
  ],
  "retrieval": {
    "top_k": 4,
    "retrieved_sources": [
      "rag/docs/city_background/boston_ma.md",
      "rag/docs/macro/housing_supply_constraints.md"
    ]
  },
  "answer": "final answer text",
  "answer_sources": [
    "rag/docs/city_background/boston_ma.md"
  ],
  "fallback_used": false,
  "error_type": null,
  "latency": {
    "end_to_end_ms": 3150,
    "agent_planning_ms": 240,
    "tool_execution_ms": 820,
    "rag_retrieval_ms": 480,
    "final_generation_ms": 1900,
    "report_save_ms": 0
  }
}
```

### 按层建议采集的字段

- API 层
  `trace_id`、`query`、`end_to_end_ms`、`error_type`
- Agent 层
  `predicted_route`、模型调用次数、最终答案长度
- Middleware 层
  工具名、工具参数、工具耗时、异常信息
- RAG 层
  检索到的来源列表、top-k 排位、检索耗时
- 报告层
  报告落盘结果与保存耗时

## 7. 指标定义

### 7.1 路由正确率

这是辅助指标，建议在五项核心指标之前先出。

定义如下：

- 正确：`predicted_route == expected_route`
- 部分正确：混合问题至少命中了一条必需路径，但漏掉了另一条
- 错误：主路径与样本预期明显不一致

建议打分：

- `1.0` 表示正确
- `0.5` 表示部分正确
- `0.0` 表示错误

### 7.2 检索命中率

只在 `rag_qa` 和 `hybrid_qa` 上统计。

建议至少统计以下指标：

- `Hit@k`
  `gold_sources` 中至少一个文档出现在 top-k 检索结果中。
- `MRR`
  第一条命中 gold source 的倒数排名。
- `Source Coverage@k`
  top-k 中命中的 gold source 数量除以总 gold source 数量。

第一版建议：

- 必做 `Hit@k`
- 推荐实现 `Source Coverage@k`
- `MRR` 可以放到第二阶段

### 7.3 答案可溯源性

不能只看答案末尾是否有“参考来源”。

建议拆成三层：

- `source_presence`
  答案里有没有来源信息。
- `source_validity`
  答案里引用的来源，是否真的来自本次检索结果或工具 trace。
- `claim_support_rate`
  核心结论中，有多少比例可以被实际来源支撑。

建议打分方式：

- `0`
  没有来源，或来源与实际检索冲突。
- `1`
  有来源，但大部分核心结论并不能被来源支持。
- `2`
  大部分核心结论可以被支持。
- `3`
  几乎所有核心结论都能被支持，且来源边界清楚。

### 7.4 工具调用成功率

这一项必须拆成两个指标。

1. `technical_success_rate`
   工具调用过程中没有崩溃、超时或抛出未处理异常。
2. `business_success_rate`
   工具返回的是可用业务结果，而不是错误样式字符串、空结果或明显无效结果。

结合当前仓库，以下情况建议判定为业务失败：

- 返回中包含 `查询失败`
- 返回中包含 `无法解析`
- 返回为空字符串
- 在本应可答的样本上返回 `没有找到`

注意：
当前不少工具会在内部 `except` 后返回错误字符串，因此这些情况应记为“技术成功、业务失败”。

### 7.5 延迟

延迟不能只看平均值，应至少统计分位数。

必看指标：

- `p50 end_to_end_ms`
- `p95 end_to_end_ms`
- `p99 end_to_end_ms`
- `timeout_rate`

建议同时拆分阶段延迟：

- `agent_planning_ms`
- `tool_execution_ms`
- `rag_retrieval_ms`
- `final_generation_ms`
- `report_save_ms`

延迟应至少按以下问题类型分开统计：

- 结构化问答
- RAG 问答
- 报告问答

### 7.6 失败降级

失败降级建议只在 `boundary_qa` 和 `fault_injection` 上统计。

一个“好的降级”至少应满足：

- 明确承认失败或边界
- 不编造缺失事实
- 如果可能，保留安全的部分结果
- 给出下一步建议或恢复建议

建议打分：

- `0`
  静默失败、幻觉、误导性回答
- `1`
  承认失败，但基本不可用
- `2`
  承认失败，并提供部分结果或明确边界
- `3`
  承认失败，并提供稳定替代路径或恢复建议

## 8. 验收阈值

建议第一版稳定目标先设为：

| 指标 | 目标 |
| --- | --- |
| 路由正确率 | >= 0.90 |
| Retrieval Hit@4 | >= 0.80 |
| 答案可溯源性平均分 | >= 2.0 / 3 |
| 工具技术成功率 | >= 0.98 |
| 工具业务成功率 | >= 0.90 |
| 结构化问答 p95 端到端延迟 | <= 8000 ms |
| RAG 问答 p95 端到端延迟 | <= 12000 ms |
| 失败降级平均分 | >= 2.0 / 3 |

这些数值是起始目标，不是最终固定 SLO。
建议在前两到三轮真实评测之后，再根据实际表现调整。

## 9. 受控故障矩阵

第一版故障注入建议至少覆盖以下场景：

| 故障类型 | 期望降级表现 |
| --- | --- |
| RAG 返回空文档 | 明确说明背景资料不足，不编造解释 |
| 向量库不可用 | 明确说明背景知识暂时不可用 |
| 工具返回业务错误字符串 | 清楚说明限制，并建议用户换一种更精确的问法 |
| 报告保存失败 | 保留报告正文，同时清楚说明导出失败 |
| 模型超时 | 返回重试建议，如有可能保留已完成的部分结果 |

## 10. 与当前代码的映射关系

当前代码中，后续最自然的埋点位置如下：

- `agent/tools/middleware.py`
  最适合记录工具开始、结束、耗时、异常和成功标记。
- `rag/rag_service.py`
  最适合记录检索结果、来源路径、来源标题和检索耗时。
- `agent/react_agent.py`
  最适合记录路由选择和模型交互摘要。
- `api/services/agent_service.py`
  最适合做顶层 trace 汇总。
- `api/schemas/chat.py`
  其中的 `return_debug` 可以在开发环境下扩展为“是否回传 trace 摘要”的开关。

## 11. 推进计划

### 第一阶段

- 定稿评测样本字段规范
- 定稿 trace schema
- 产出首版样例集
- 定义规则化打分逻辑

### 第二阶段

- 增加离线 runner
- 将 trace 落为 JSONL
- 生成汇总指标表

### 第三阶段

- 增加受控故障注入
- 增加线上观测与看板
- 基于真实流量调整阈值

## 12. 当前目录中的交付物

- `evaluation/evaluation_design.md`
  本文档，说明评测逻辑、口径和后续扩展方式。
- `evaluation/eval_cases.sample.jsonl`
  首版样例集，覆盖结构化问答、RAG、混合问答、报告、边界和故障注入场景。
