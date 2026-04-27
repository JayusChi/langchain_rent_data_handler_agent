from fastapi import FastAPI, Request

from api.core.exceptions import ServiceError
from api.core.responses import build_error_response
from api.core.settings import get_settings
from api.lifespan import app_lifespan
from api.routers.chat import router as chat_router
from api.routers.health import router as health_router
from api.routers.metadata import router as metadata_router
from api.routers.reports import router as reports_router
from api.schemas.common import ApiInfoResponse
from utils.logger_handler import logger


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=settings.app_description,
    lifespan=app_lifespan,
)

app.include_router(health_router)
app.include_router(metadata_router)
app.include_router(chat_router)
app.include_router(reports_router)


@app.get("/", response_model=ApiInfoResponse, summary="API 根路径")
def root() -> ApiInfoResponse:
    """返回 API 基本信息和常用入口。"""
    return ApiInfoResponse(
        service=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        health_url="/health",
    )


@app.exception_handler(ServiceError)
async def handle_service_error(_: Request, exc: ServiceError):
    """将业务异常统一转为 JSON 响应。"""
    return build_error_response(
        status_code=exc.status_code,
        error_code=exc.error_code,
        error_message=exc.error_message,
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(_: Request, exc: Exception):
    """兜底异常处理，避免把内部堆栈直接暴露给客户端。"""
    logger.error("[FastAPI] 未处理异常：%s", str(exc), exc_info=True)
    return build_error_response(
        status_code=500,
        error_code="internal_server_error",
        error_message="服务内部发生未预期错误，请稍后重试。",
    )
