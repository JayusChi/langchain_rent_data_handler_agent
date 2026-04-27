from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_health_endpoint_returns_expected_fields():
    """健康检查接口应返回基础状态字段。"""
    response = client.get("/health")

    assert response.status_code == 200

    payload = response.json()
    assert payload["service"] == "rent-analysis-api"
    assert payload["version"] == "0.1.0"
    assert payload["data_ready"] is True
    assert payload["prompts_ready"] is True
    assert payload["report_dir_ready"] is True
