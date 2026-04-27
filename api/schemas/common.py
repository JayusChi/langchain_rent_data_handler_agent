from pydantic import BaseModel, Field


class ApiInfoResponse(BaseModel):
    """根路径信息响应。"""

    service: str = Field(description="服务名称")
    version: str = Field(description="服务版本")
    docs_url: str = Field(description="Swagger 文档路径")
    health_url: str = Field(description="健康检查路径")


class HealthResponse(BaseModel):
    """健康检查响应。"""

    status: str = Field(description="整体状态，ok 或 degraded")
    service: str = Field(description="服务名称")
    version: str = Field(description="服务版本")
    data_ready: bool = Field(description="租金 CSV 数据文件是否可用")
    chroma_ready: bool = Field(description="Chroma 数据目录是否存在")
    prompts_ready: bool = Field(description="提示词配置文件是否存在")
    report_dir_ready: bool = Field(description="报告输出目录是否可写")


class ErrorResponse(BaseModel):
    """统一错误响应。"""

    error_code: str = Field(description="错误码")
    error_message: str = Field(description="错误描述")
