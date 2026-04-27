from fastapi import APIRouter, Request

from api.lifespan import collect_startup_checks
from api.core.settings import get_settings
from api.schemas.common import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="健康检查")
def health_check(request: Request) -> HealthResponse:
    """返回基础依赖和目录可用状态。"""
    settings = get_settings()
    startup_checks = getattr(request.app.state, "startup_checks", None) or collect_startup_checks()
    is_ok = all(startup_checks.values()) if startup_checks else False

    return HealthResponse(
        status="ok" if is_ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        data_ready=startup_checks.get("data_ready", False),
        chroma_ready=startup_checks.get("chroma_ready", False),
        prompts_ready=startup_checks.get("prompts_ready", False),
        report_dir_ready=startup_checks.get("report_dir_ready", False),
    )
