from fastapi import APIRouter, Depends

from api.deps import get_agent_service, get_report_file_service
from api.schemas.chat import ChatRequest, ChatResponse


router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse, summary="普通对话问答")
def chat(
    payload: ChatRequest,
    agent_service=Depends(get_agent_service),
    report_file_service=Depends(get_report_file_service),
) -> ChatResponse:
    """调用现有 Agent 完成一次问答。"""
    result = agent_service.chat(payload.query)

    if result["is_report"]:
        file_info = report_file_service.save_report(result["answer"], payload.query)
        result["report_file_path"] = file_info["report_file_path"]
        result["report_file_name"] = file_info["report_file_name"]
    else:
        result["report_file_path"] = None
        result["report_file_name"] = None

    return ChatResponse(**result)
