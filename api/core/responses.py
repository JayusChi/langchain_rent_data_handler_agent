from fastapi.responses import JSONResponse

from api.schemas.common import ErrorResponse


def build_error_response(
    *,
    status_code: int,
    error_code: str,
    error_message: str,
) -> JSONResponse:
    """构建统一的错误响应。"""
    payload = ErrorResponse(
        error_code=error_code,
        error_message=error_message,
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())
