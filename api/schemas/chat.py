from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """普通问答请求。"""

    query: str = Field(..., min_length=1, description="用户输入的问题")
    return_debug: bool = Field(
        default=False,
        description="是否返回额外调试信息；当前版本预留，暂未输出。",
    )


class ChatResponse(BaseModel):
    """普通问答响应。"""

    query: str = Field(description="用户原始问题")
    answer: str = Field(description="Agent 最终回答")
    is_report: bool = Field(description="当前问题是否被识别为报告类请求")
    report_file_path: str | None = Field(
        default=None,
        description="如果当前问题被识别为报告类请求，则返回已保存报告的绝对路径。",
    )
    report_file_name: str | None = Field(
        default=None,
        description="如果当前问题被识别为报告类请求，则返回已保存报告的文件名。",
    )
