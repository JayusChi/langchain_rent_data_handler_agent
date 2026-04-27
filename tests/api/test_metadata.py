from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_metadata_overview_endpoint_returns_dataset_summary():
    """数据概览接口应返回首页可用的统计字段。"""
    response = client.get("/metadata/overview")

    assert response.status_code == 200

    payload = response.json()
    assert "start_date" in payload
    assert "end_date" in payload
    assert "msa_count" in payload
    assert "state_count" in payload
    assert "missing_rate" in payload
    assert "record_count" in payload
