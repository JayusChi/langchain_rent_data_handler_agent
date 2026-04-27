from fastapi.testclient import TestClient

from api.deps import get_agent_service, get_report_file_service
from api.main import app


class FakeAgentService:
    """用于测试的假 Agent 服务。"""

    def chat(self, query: str) -> dict:
        return {
            "query": query,
            "answer": "这是测试返回的回答。",
            "is_report": False,
        }


class FakeReportAgentService:
    """用于测试报告场景的假 Agent 服务。"""

    def chat(self, query: str) -> dict:
        return {
            "query": query,
            "answer": "# 测试报告\n\n这是报告正文。",
            "is_report": True,
        }


class FakeReportFileService:
    """用于测试的假报告文件服务。"""

    def save_report(self, report_content: str, query: str) -> dict:
        return {
            "report_file_path": "D:/fake/chat_report.md",
            "report_file_name": "chat_report.md",
        }


client = TestClient(app)


def test_chat_endpoint_uses_overridden_agent_service():
    """对话接口应返回依赖注入后的假数据，避免真实调用模型。"""
    app.dependency_overrides[get_agent_service] = lambda: FakeAgentService()
    app.dependency_overrides[get_report_file_service] = lambda: FakeReportFileService()

    try:
        response = client.post("/chat", json={"query": "纽约 2024 年 6 月租金是多少？"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == "纽约 2024 年 6 月租金是多少？"
    assert payload["answer"] == "这是测试返回的回答。"
    assert payload["is_report"] is False
    assert payload["report_file_path"] is None
    assert payload["report_file_name"] is None


def test_chat_endpoint_returns_report_file_info_when_backend_detects_report():
    """如果后端识别为报告类请求，/chat 也应返回已保存报告的文件信息。"""
    app.dependency_overrides[get_agent_service] = lambda: FakeReportAgentService()
    app.dependency_overrides[get_report_file_service] = lambda: FakeReportFileService()

    try:
        response = client.post("/chat", json={"query": "帮我生成一份芝加哥租金分析报告"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["is_report"] is True
    assert payload["report_file_path"] == "D:/fake/chat_report.md"
    assert payload["report_file_name"] == "chat_report.md"


def test_chat_endpoint_rejects_empty_query():
    """空字符串请求应返回 422 校验错误。"""
    response = client.post("/chat", json={"query": ""})

    assert response.status_code == 422
