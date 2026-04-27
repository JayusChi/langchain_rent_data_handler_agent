"""
第一版离线评测脚本（零侵入版）
================================

设计目标：
1. 不修改现有业务代码，只通过新增脚本完成第一轮离线评测。
2. 直接在本地进程内调用 FastAPI app，避免用户必须先手动启动服务。
3. 先产出“可马上落地”的基础评测结果：
   - HTTP 成功率 / 预期状态码命中率
   - 端到端延迟
   - 报告路由是否生效（仅能粗粒度识别 report / non-report）
   - 答案中是否包含“参考来源”
   - must_include / must_not_include 规则是否命中
4. 明确承认第一版能力边界：
   - 不能准确计算真实 Hit@k
   - 不能准确统计真实工具调用成功率
   - 不能做真正的故障注入
   这些都需要后续增加埋点或注入能力。

为什么使用 TestClient：
1. 它可以直接复用当前 FastAPI 路由和依赖注入逻辑。
2. 不需要额外起服务，也不依赖网络端口。
3. 对“第一版 baseline”来说足够稳定、足够轻量。
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient


# 将项目根目录加入 sys.path，保证脚本可在 evaluation/ 目录下直接运行。
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.main import app  # noqa: E402
from utils.logger_handler import logger as project_logger  # noqa: E402


# 第一版用来判断“回答里是否出现明显失败信号”的关键词。
# 注意：
# 1. 这里只是粗粒度规则，不代表真实业务成败判定。
# 2. 对 boundary_qa 这类本来就期望失败提示的样本，最终是否算通过，
#    仍然要结合 must_include / must_not_include / expected_http_status 来判断。
FAILURE_SIGNAL_KEYWORDS = [
    "查询失败",
    "无法解析",
    "没有生成有效回答",
    "Agent 执行失败",
    "服务内部发生未预期错误",
]


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="运行第一版零侵入离线评测，并生成 JSONL / JSON / Markdown 结果。"
    )
    parser.add_argument(
        "--dataset",
        default=str(PROJECT_ROOT / "evaluation" / "eval_cases.sample.jsonl"),
        help="评测样本集路径，默认使用 evaluation/eval_cases.sample.jsonl",
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "evaluation" / "results"),
        help="评测结果输出目录，默认写入 evaluation/results",
    )
    parser.add_argument(
        "--case-ids",
        nargs="*",
        default=None,
        help="只运行指定 case_id，可传多个，例如 --case-ids rag_001 rag_002",
    )
    parser.add_argument(
        "--include-categories",
        nargs="*",
        default=None,
        help="只运行指定类别，例如 --include-categories structured_qa rag_qa",
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        default=None,
        help="最多运行多少条样本，便于快速 smoke test",
    )
    parser.add_argument(
        "--force-reports-endpoint",
        action="store_true",
        help=(
            "默认情况下，report_qa 会走 /chat，用于观察报告关键词路由是否生效。"
            "开启此开关后，report_qa 会强制走 /reports。"
        ),
    )
    parser.add_argument(
        "--verbose-agent-logs",
        action="store_true",
        help="默认会压低业务侧 INFO 日志，开启后保留原始 Agent 日志输出。",
    )
    return parser.parse_args()


def configure_console_logging(verbose_agent_logs: bool) -> None:
    """
    配置控制台日志级别。

    说明：
    当前项目自定义 logger 同时写控制台和文件。
    第一版评测更关心进度和汇总，因此默认将控制台日志压到 WARNING，
    避免 FastAPI / Agent INFO 日志刷屏。
    文件日志仍然保留原有级别，不影响排障。
    """
    if verbose_agent_logs:
        return

    for handler in project_logger.handlers:
        if isinstance(handler, logging.FileHandler):
            continue
        if isinstance(handler, logging.StreamHandler):
            handler.setLevel(logging.WARNING)


def load_cases(dataset_path: Path) -> list[dict[str, Any]]:
    """
    读取 JSONL 评测集。

    每行一条 JSON 对象，返回按文件顺序排列的样本列表。
    """
    cases: list[dict[str, Any]] = []

    with dataset_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                cases.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"评测集第 {line_number} 行不是合法 JSON：{exc}") from exc

    return cases


def filter_cases(
    cases: list[dict[str, Any]],
    case_ids: list[str] | None,
    include_categories: list[str] | None,
    max_cases: int | None,
) -> list[dict[str, Any]]:
    """按 case_id、类别和数量上限过滤样本。"""
    filtered = cases

    if case_ids:
        case_id_set = set(case_ids)
        filtered = [case for case in filtered if case["case_id"] in case_id_set]

    if include_categories:
        category_set = set(include_categories)
        filtered = [case for case in filtered if case["category"] in category_set]

    if max_cases is not None:
        filtered = filtered[:max_cases]

    return filtered


def choose_endpoint(case: dict[str, Any], force_reports_endpoint: bool) -> tuple[str, dict[str, Any]]:
    """
    为样本选择要调用的 API 路径和请求体。

    第一版默认策略：
    1. 普通问答、RAG、混合问答、边界问答都走 /chat。
    2. report_qa 默认也走 /chat，这样可以顺便观察 is_report 路由是否生效。
    3. 如果传入 --force-reports-endpoint，则 report_qa 强制走 /reports。
    """
    category = case["category"]
    query = case["query"]

    if category == "report_qa" and force_reports_endpoint:
        return "/reports", {"query": query, "save_file": True}

    return "/chat", {"query": query, "return_debug": False}


def flatten_json_to_text(value: Any) -> str:
    """
    将任意 JSON 结构尽量拍平成字符串，便于做 must_include / must_not_include 判断。

    使用场景：
    - `/chat` 成功响应中的 `answer`
    - `/reports` 成功响应中的 `report_content`
    - 422 或 500 等错误响应中的 `detail` / `error_message`
    """
    if value is None:
        return ""

    if isinstance(value, str):
        return value

    if isinstance(value, (int, float, bool)):
        return str(value)

    if isinstance(value, list):
        return "\n".join(flatten_json_to_text(item) for item in value)

    if isinstance(value, dict):
        parts: list[str] = []
        for key, item in value.items():
            parts.append(str(key))
            parts.append(flatten_json_to_text(item))
        return "\n".join(part for part in parts if part)

    return str(value)


def extract_response_text(endpoint: str, response_json: Any) -> str:
    """
    从不同响应结构中提取“用于判分的主文本”。

    优先级说明：
    1. `/chat` 的主文本是 `answer`
    2. `/reports` 的主文本是 `report_content`
    3. 统一错误响应优先读 `error_message`
    4. FastAPI 422 默认校验错误通常读 `detail`
    5. 兜底再对整个 JSON 做拍平
    """
    if isinstance(response_json, dict):
        if endpoint == "/chat" and isinstance(response_json.get("answer"), str):
            return response_json["answer"]

        if endpoint == "/reports" and isinstance(response_json.get("report_content"), str):
            return response_json["report_content"]

        if isinstance(response_json.get("error_message"), str):
            return response_json["error_message"]

        if "detail" in response_json:
            return flatten_json_to_text(response_json["detail"])

    return flatten_json_to_text(response_json)


def contains_all_keywords(text: str, keywords: list[str]) -> tuple[bool, list[str]]:
    """检查文本是否包含所有给定关键词。"""
    missing = [keyword for keyword in keywords if keyword not in text]
    return len(missing) == 0, missing


def contains_any_keyword(text: str, keywords: list[str]) -> tuple[bool, list[str]]:
    """检查文本是否包含任一给定关键词。"""
    matched = [keyword for keyword in keywords if keyword in text]
    return len(matched) > 0, matched


def percentile(values: list[float], p: float) -> float | None:
    """
    计算分位数。

    这里使用简单线性插值，避免额外引入第三方依赖。
    当列表为空时返回 None。
    """
    if not values:
        return None

    ordered = sorted(values)

    if len(ordered) == 1:
        return ordered[0]

    rank = (len(ordered) - 1) * p
    lower_index = math.floor(rank)
    upper_index = math.ceil(rank)

    if lower_index == upper_index:
        return ordered[lower_index]

    lower_value = ordered[lower_index]
    upper_value = ordered[upper_index]
    ratio = rank - lower_index
    return lower_value + (upper_value - lower_value) * ratio


def should_skip_case(case: dict[str, Any]) -> tuple[bool, str | None]:
    """
    判断样本是否应在第一版 runner 中跳过。

    当前跳过规则：
    - `requires_instrumentation == true`
      说明该样本需要真实故障注入或额外埋点，零侵入版本无法准确执行。
    """
    if case.get("requires_instrumentation", False):
        return True, "该样本依赖故障注入或额外埋点，第一版零侵入评测暂不执行。"

    return False, None


def evaluate_single_case(
    client: TestClient,
    case: dict[str, Any],
    force_reports_endpoint: bool,
) -> dict[str, Any]:
    """
    执行单条样本并返回详细结果。

    结果尽量保留“原始观测值”和“第一版规则判分结果”两部分：
    - 原始观测值方便后续复盘
    - 第一版规则判分方便快速出 baseline
    """
    skip, skip_reason = should_skip_case(case)
    if skip:
        return {
            "case_id": case["case_id"],
            "category": case["category"],
            "skipped": True,
            "skip_reason": skip_reason,
        }

    endpoint, payload = choose_endpoint(case, force_reports_endpoint)

    start_time = time.perf_counter()
    response = client.post(endpoint, json=payload)
    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    try:
        response_json = response.json()
    except Exception:
        response_json = {"raw_text": response.text}

    response_text = extract_response_text(endpoint, response_json)

    # must_include：所有关键词都必须出现。
    must_include = case.get("must_include", [])
    must_include_pass, missing_keywords = contains_all_keywords(response_text, must_include)

    # must_not_include：任何一个关键词出现都算失败。
    must_not_include = case.get("must_not_include", [])
    must_not_include_hit, forbidden_keywords = contains_any_keyword(response_text, must_not_include)
    must_not_include_pass = not must_not_include_hit

    # 粗粒度来源识别：第一版只能看回答中是否出现“参考来源”。
    source_presence = "参考来源" in response_text

    # 粗粒度业务失败信号：用于后续汇总“可能失败”的回答比例。
    business_failure_signal, matched_failure_signals = contains_any_keyword(
        response_text, FAILURE_SIGNAL_KEYWORDS
    )

    expected_http_status = case.get("expected_http_status", 200)
    http_status_match = response.status_code == expected_http_status
    latency_budget_ms = case.get("latency_budget_ms")
    latency_budget_pass = latency_budget_ms is None or latency_ms <= latency_budget_ms

    # 第一版只能粗粒度判断报告路由：
    # 对 /chat 响应，如果存在 is_report，则可以判断“报告关键词是否被识别为报告请求”。
    report_route_flag = None
    report_route_flag_match = None
    report_file_created = None

    if endpoint == "/chat" and isinstance(response_json, dict):
        if "is_report" in response_json:
            report_route_flag = bool(response_json["is_report"])
            expected_is_report = case.get("expected_route") == "report"
            report_route_flag_match = report_route_flag == expected_is_report

        if case["category"] == "report_qa":
            report_file_created = bool(response_json.get("report_file_path"))

    # 对强制走 /reports 的情况，无法再观察 is_report 路由，只能看是否生成了文件。
    if endpoint == "/reports" and isinstance(response_json, dict):
        report_file_created = bool(response_json.get("report_file_path"))

    # 第一版 case 通过规则：
    # 1. 状态码符合预期
    # 2. must_include 满足
    # 3. must_not_include 不命中
    # 4. 如果能观察到 report 路由标记，则要求它与预期一致
    pass_conditions = [
        http_status_match,
        must_include_pass,
        must_not_include_pass,
    ]

    if report_route_flag_match is not None:
        pass_conditions.append(report_route_flag_match)

    case_pass = all(pass_conditions)

    # 为了让结果文件更易读，只保留回答预览，避免 JSONL 过长。
    answer_preview = response_text[:220].replace("\n", " ")

    return {
        "case_id": case["case_id"],
        "category": case["category"],
        "severity": case.get("severity"),
        "skipped": False,
        "endpoint": endpoint,
        "query": case["query"],
        "expected_http_status": expected_http_status,
        "actual_http_status": response.status_code,
        "http_status_match": http_status_match,
        "latency_ms": latency_ms,
        "latency_budget_ms": latency_budget_ms,
        "latency_budget_pass": latency_budget_pass,
        "must_include_pass": must_include_pass,
        "missing_keywords": missing_keywords,
        "must_not_include_pass": must_not_include_pass,
        "forbidden_keywords": forbidden_keywords,
        "source_presence": source_presence,
        "business_failure_signal": business_failure_signal,
        "matched_failure_signals": matched_failure_signals,
        "report_route_flag": report_route_flag,
        "report_route_flag_match": report_route_flag_match,
        "report_file_created": report_file_created,
        "case_pass": case_pass,
        "answer_preview": answer_preview,
    }


def summarize_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """
    汇总评测结果。

    第一版 summary 主要回答这些问题：
    1. 总共多少样本，跑了多少，跳过多少
    2. 粗粒度通过率如何
    3. 延迟表现如何
    4. 哪些类别表现较弱
    5. 哪些指标这版暂时无法准确评
    """
    executed = [item for item in results if not item.get("skipped", False)]
    skipped = [item for item in results if item.get("skipped", False)]
    passed = [item for item in executed if item.get("case_pass")]
    http_status_matched = [item for item in executed if item.get("http_status_match")]
    actual_200_cases = [item for item in executed if item.get("actual_http_status") == 200]
    content_rule_passed = [
        item
        for item in executed
        if item.get("must_include_pass") and item.get("must_not_include_pass")
    ]
    failure_signal_cases = [item for item in executed if item.get("business_failure_signal")]

    latencies = [item["latency_ms"] for item in executed if isinstance(item.get("latency_ms"), (int, float))]
    source_cases = [
        item
        for item in executed
        if item["category"] in {"rag_qa", "hybrid_qa", "report_qa"} and item["actual_http_status"] == 200
    ]
    report_cases = [item for item in executed if item["category"] == "report_qa" and item["actual_http_status"] == 200]
    route_observable_cases = [
        item for item in executed if item.get("report_route_flag_match") is not None
    ]

    per_category: dict[str, dict[str, Any]] = {}
    for item in executed:
        category = item["category"]
        bucket = per_category.setdefault(
            category,
            {
                "executed": 0,
                "passed": 0,
                "latencies": [],
            },
        )
        bucket["executed"] += 1
        if item["case_pass"]:
            bucket["passed"] += 1
        if isinstance(item.get("latency_ms"), (int, float)):
            bucket["latencies"].append(item["latency_ms"])

    per_category_summary: dict[str, dict[str, Any]] = {}
    for category, bucket in per_category.items():
        category_latencies = bucket["latencies"]
        per_category_summary[category] = {
            "executed": bucket["executed"],
            "passed": bucket["passed"],
            "pass_rate": round(bucket["passed"] / bucket["executed"], 4) if bucket["executed"] else None,
            "avg_latency_ms": round(sum(category_latencies) / len(category_latencies), 2)
            if category_latencies
            else None,
            "p95_latency_ms": round(percentile(category_latencies, 0.95), 2)
            if category_latencies
            else None,
        }

    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_cases": len(results),
        "executed_cases": len(executed),
        "skipped_cases": len(skipped),
        "passed_cases": len(passed),
        "overall_pass_rate": round(len(passed) / len(executed), 4) if executed else None,
        "http_status_match_rate": round(len(http_status_matched) / len(executed), 4) if executed else None,
        "actual_200_rate": round(len(actual_200_cases) / len(executed), 4) if executed else None,
        "content_rule_pass_rate": round(len(content_rule_passed) / len(executed), 4) if executed else None,
        "failure_signal_rate": round(len(failure_signal_cases) / len(executed), 4) if executed else None,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else None,
        "p50_latency_ms": round(percentile(latencies, 0.50), 2) if latencies else None,
        "p95_latency_ms": round(percentile(latencies, 0.95), 2) if latencies else None,
        "p99_latency_ms": round(percentile(latencies, 0.99), 2) if latencies else None,
        "source_presence_rate": round(
            sum(1 for item in source_cases if item["source_presence"]) / len(source_cases), 4
        )
        if source_cases
        else None,
        "report_route_flag_match_rate": round(
            sum(1 for item in route_observable_cases if item["report_route_flag_match"]) / len(route_observable_cases), 4
        )
        if route_observable_cases
        else None,
        "report_file_created_rate": round(
            sum(1 for item in report_cases if item["report_file_created"]) / len(report_cases), 4
        )
        if report_cases
        else None,
        "per_category": per_category_summary,
        "unsupported_metrics": [
            "真实检索命中率 Hit@k：当前版本未记录 top-k 检索结果，无法准确计算。",
            "真实工具调用成功率：当前版本未记录工具级 trace，只能用回答文本做粗粒度判断。",
            "精确路由正确率：当前版本只能通过 is_report 粗粒度识别报告路由，无法区分 structured / rag / hybrid。",
            "故障注入评测：当前版本没有对 RAG 空结果、工具异常、报告保存失败做真实注入，相关样本已跳过。",
        ],
    }


def build_markdown_summary(summary: dict[str, Any], results: list[dict[str, Any]]) -> str:
    """生成中文 Markdown 汇总，便于直接阅读。"""
    failed_cases = [
        item for item in results
        if not item.get("skipped", False) and not item.get("case_pass", False)
    ]
    skipped_cases = [item for item in results if item.get("skipped", False)]

    lines: list[str] = []
    lines.append("# 第一版离线评测结果")
    lines.append("")
    lines.append(f"- 生成时间：{summary['generated_at']}")
    lines.append(f"- 总样本数：{summary['total_cases']}")
    lines.append(f"- 实际执行：{summary['executed_cases']}")
    lines.append(f"- 跳过样本：{summary['skipped_cases']}")
    lines.append(f"- 通过样本：{summary['passed_cases']}")
    lines.append(f"- 整体通过率：{summary['overall_pass_rate']}")
    lines.append(f"- 状态码命中率：{summary['http_status_match_rate']}")
    lines.append(f"- 实际 200 响应率：{summary['actual_200_rate']}")
    lines.append(f"- 文本规则通过率：{summary['content_rule_pass_rate']}")
    lines.append(f"- 失败信号出现率：{summary['failure_signal_rate']}")
    lines.append("")
    lines.append("## 1. 总体指标")
    lines.append("")
    lines.append(f"- 平均延迟：{summary['avg_latency_ms']} ms")
    lines.append(f"- p50 延迟：{summary['p50_latency_ms']} ms")
    lines.append(f"- p95 延迟：{summary['p95_latency_ms']} ms")
    lines.append(f"- p99 延迟：{summary['p99_latency_ms']} ms")
    lines.append(f"- RAG / 混合 / 报告类回答中出现“参考来源”的比例：{summary['source_presence_rate']}")
    lines.append(f"- 可观测到的报告路由标记匹配率：{summary['report_route_flag_match_rate']}")
    lines.append(f"- 报告文件创建率：{summary['report_file_created_rate']}")
    lines.append("")
    lines.append("## 2. 分类别结果")
    lines.append("")
    lines.append("| 类别 | 执行数 | 通过数 | 通过率 | 平均延迟(ms) | p95 延迟(ms) |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")

    for category, bucket in summary["per_category"].items():
        lines.append(
            f"| {category} | {bucket['executed']} | {bucket['passed']} | "
            f"{bucket['pass_rate']} | {bucket['avg_latency_ms']} | {bucket['p95_latency_ms']} |"
        )

    lines.append("")
    lines.append("## 3. 跳过样本")
    lines.append("")

    if skipped_cases:
        for item in skipped_cases:
            lines.append(f"- `{item['case_id']}`：{item['skip_reason']}")
    else:
        lines.append("- 无")

    lines.append("")
    lines.append("## 4. 未通过样本")
    lines.append("")

    if failed_cases:
        for item in failed_cases:
            lines.append(
                f"- `{item['case_id']}`：状态码匹配={item['http_status_match']}，"
                f"must_include={item['must_include_pass']}，must_not_include={item['must_not_include_pass']}，"
                f"报告路由匹配={item['report_route_flag_match']}，延迟={item['latency_ms']} ms，"
                f"预览：{item['answer_preview']}"
            )
    else:
        lines.append("- 无")

    lines.append("")
    lines.append("## 5. 当前版本无法准确评估的指标")
    lines.append("")
    for item in summary["unsupported_metrics"]:
        lines.append(f"- {item}")

    lines.append("")
    lines.append("## 6. 说明")
    lines.append("")
    lines.append("- 第一版评测为零侵入方案，因此更适合做 baseline，而不是最终精确评测。")
    lines.append("- 如果下一步要补齐检索命中率、工具成功率和故障降级，需要在 middleware、RAG 层和 AgentService 增加轻量 trace。")

    return "\n".join(lines) + "\n"


def save_artifacts(
    output_dir: Path,
    timestamp: str,
    results: list[dict[str, Any]],
    summary: dict[str, Any],
) -> dict[str, Path]:
    """保存 JSONL、JSON 和 Markdown 三类产物。"""
    output_dir.mkdir(parents=True, exist_ok=True)

    results_jsonl_path = output_dir / f"baseline_eval_results_{timestamp}.jsonl"
    summary_json_path = output_dir / f"baseline_eval_summary_{timestamp}.json"
    summary_md_path = output_dir / f"baseline_eval_summary_{timestamp}.md"

    with results_jsonl_path.open("w", encoding="utf-8") as file:
        for item in results:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")

    with summary_json_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)

    with summary_md_path.open("w", encoding="utf-8") as file:
        file.write(build_markdown_summary(summary, results))

    return {
        "results_jsonl": results_jsonl_path,
        "summary_json": summary_json_path,
        "summary_md": summary_md_path,
    }


def main() -> int:
    """脚本主入口。"""
    args = parse_args()
    configure_console_logging(args.verbose_agent_logs)

    dataset_path = Path(args.dataset).resolve()
    output_dir = Path(args.output_dir).resolve()

    if not dataset_path.exists():
        print(f"[错误] 评测集不存在：{dataset_path}")
        return 1

    try:
        cases = load_cases(dataset_path)
    except Exception as exc:
        print(f"[错误] 读取评测集失败：{exc}")
        return 1

    cases = filter_cases(
        cases=cases,
        case_ids=args.case_ids,
        include_categories=args.include_categories,
        max_cases=args.max_cases,
    )

    if not cases:
        print("[错误] 过滤后没有可执行样本，请检查 case_ids / include_categories / max_cases。")
        return 1

    print(f"[信息] 本次准备处理 {len(cases)} 条样本。")

    results: list[dict[str, Any]] = []
    with TestClient(app) as client:
        for index, case in enumerate(cases, start=1):
            print(f"[进度] {index}/{len(cases)} -> {case['case_id']} ({case['category']})")
            result = evaluate_single_case(
                client=client,
                case=case,
                force_reports_endpoint=args.force_reports_endpoint,
            )
            results.append(result)

    summary = summarize_results(results)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    artifact_paths = save_artifacts(output_dir, timestamp, results, summary)

    print("[完成] 第一版离线评测已结束。")
    print(f"[结果] 明细 JSONL：{artifact_paths['results_jsonl']}")
    print(f"[结果] 汇总 JSON：{artifact_paths['summary_json']}")
    print(f"[结果] 汇总 Markdown：{artifact_paths['summary_md']}")
    print(
        "[摘要] "
        f"执行 {summary['executed_cases']} 条，"
        f"跳过 {summary['skipped_cases']} 条，"
        f"通过 {summary['passed_cases']} 条，"
        f"整体通过率 {summary['overall_pass_rate']}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
