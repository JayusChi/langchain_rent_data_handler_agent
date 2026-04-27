from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    """报告生成请求。"""

    query: str = Field(..., min_length=1, description="报告主题或用户问题")
    save_file: bool = Field(default=True, description="是否将生成的 Markdown 报告保存到本地")


class ReportResponse(BaseModel):
    """报告生成响应。"""

    query: str = Field(description="用户原始问题")
    report_content: str = Field(description="Markdown 报告正文")
    report_file_path: str | None = Field(default=None, description="已保存报告的绝对路径")
    report_file_name: str | None = Field(default=None, description="已保存报告的文件名")
