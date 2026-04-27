from langchain_core.messages import AIMessage

from agent.react_agent import ReactAgent
from api.core.exceptions import ServiceError
from utils.logger_handler import logger


class AgentService:
    """对现有 ReactAgent 的轻量封装。"""

    def __init__(self, agent: ReactAgent | None = None):
        self.agent = agent or ReactAgent()

    def _collect_answer(self, current_agent, query: str) -> str:
        """复用 Agent 的执行逻辑，收集最终可展示回答。"""
        input_dict = {
            "messages": [
                {"role": "user", "content": query},
            ]
        }

        final_answer = ""

        try:
            for chunk in current_agent.stream(input_dict, stream_mode="values"):
                latest_message = chunk["messages"][-1]

                if not isinstance(latest_message, AIMessage):
                    continue

                if getattr(latest_message, "tool_calls", None):
                    continue

                if latest_message.content:
                    final_answer = latest_message.content.strip()
        except Exception as exc:
            logger.error("[FastAPI Chat] Agent 执行失败：%s", str(exc), exc_info=True)
            raise ServiceError(
                error_code="agent_execution_failed",
                error_message=f"Agent 执行失败：{str(exc)}",
                status_code=500,
            ) from exc

        if not final_answer:
            raise ServiceError(
                error_code="agent_empty_answer",
                error_message="Agent 没有生成有效回答，请稍后重试。",
                status_code=500,
            )

        return final_answer

    def chat(self, query: str) -> dict:
        """普通问答，根据现有规则自动判断是否为报告请求。"""
        if not query.strip():
            raise ServiceError(
                error_code="empty_query",
                error_message="query 不能为空。",
                status_code=400,
            )

        is_report = self.agent.is_report_request(query)
        current_agent = self.agent.report_agent if is_report else self.agent.agent
        answer = self._collect_answer(current_agent, query)

        return {
            "query": query,
            "answer": answer,
            "is_report": is_report,
        }

    def generate_report(self, query: str) -> dict:
        """强制使用报告 Agent 生成 Markdown 内容。"""
        if not query.strip():
            raise ServiceError(
                error_code="empty_query",
                error_message="query 不能为空。",
                status_code=400,
            )

        report_content = self._collect_answer(self.agent.report_agent, query)

        return {
            "query": query,
            "report_content": report_content,
        }
