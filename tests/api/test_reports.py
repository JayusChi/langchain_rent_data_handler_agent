from fastapi.testclient import TestClient

from api.deps import get_agent_service, get_report_file_service
from api.main import app


class FakeAgentService:
    """用于测试报告接口的假 Agent 服务。"""

    def generate_report(self, query: str) -> dict:
        return {
            "query": query,
            "report_content": "# 测试报告\n\n这是测试报告正文。",
        }


class FakeReportFileService:
    """用于测试的假报告文件服务。"""

    def save_report(self, report_content: str, query: str) -> dict:
        return {
            "report_file_path": "D:/fake/report.md",
            "report_file_name": "report.md",
        }


client = TestClient(app)


def test_reports_endpoint_returns_saved_file_info():
    """报告接口应返回生成内容和文件信息。"""
    app.dependency_overrides[get_agent_service] = lambda: FakeAgentService()
    app.dependency_overrides[get_report_file_service] = lambda: FakeReportFileService()

    try:
        response = client.post(
            "/reports",
            json={
                "query": "帮我生成一份芝加哥租金分析报告",
                "save_file": True,
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == "帮我生成一份芝加哥租金分析报告"
    assert payload["report_content"].startswith("# 测试报告")
    assert payload["report_file_name"] == "report.md"
    assert payload["report_file_path"] == "D:/fake/report.md"
