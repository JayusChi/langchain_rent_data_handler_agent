from pydantic import BaseModel, Field


class OverviewResponse(BaseModel):
    """数据概览响应。"""

    start_date: str = Field(description="数据起始日期")
    end_date: str = Field(description="数据结束日期")
    msa_count: int | str = Field(description="MSA 覆盖数量")
    state_count: int | str = Field(description="州覆盖数量")
    missing_rate: str = Field(description="租金缺失率")
    record_count: str = Field(description="总记录数")
