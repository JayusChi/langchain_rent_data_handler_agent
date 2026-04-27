from fastapi import APIRouter, Depends

from api.deps import get_overview_service
from api.schemas.metadata import OverviewResponse


router = APIRouter(prefix="/metadata", tags=["metadata"])


@router.get("/overview", response_model=OverviewResponse, summary="获取数据概览")
def get_data_overview(overview_service=Depends(get_overview_service)) -> OverviewResponse:
    """返回首页指标和 API 共用的数据概览信息。"""
    overview = overview_service.get_data_overview()
    return OverviewResponse(**overview)
