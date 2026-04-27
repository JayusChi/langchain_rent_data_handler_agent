from fastapi import APIRouter, Depends

from api.deps import get_agent_service, get_report_file_service
from api.schemas.reports import ReportRequest, ReportResponse


router = APIRouter(tags=["reports"])


@router.post("/reports", response_model=ReportResponse, summary="生成 Markdown 报告")
def generate_report(
    payload: ReportRequest,
    agent_service=Depends(get_agent_service),
    report_file_service=Depends(get_report_file_service),
) -> ReportResponse:
    """强制走报告模式生成内容，并可选择保存到本地。"""
    result = agent_service.generate_report(payload.query)
    file_info = {
        "report_file_path": None,
        "report_file_name": None,
    }

    if payload.save_file:
        file_info = report_file_service.save_report(
            result["report_content"],
            payload.query,
        )

    return ReportResponse(
        query=result["query"],
        report_content=result["report_content"],
        report_file_path=file_info["report_file_path"],
        report_file_name=file_info["report_file_name"],
    )
