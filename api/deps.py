from functools import lru_cache

from api.core.settings import ApiSettings, get_settings


@lru_cache
def get_agent_service():
    """延迟创建 AgentService，避免导入 API 时就初始化模型层。"""
    from api.services.agent_service import AgentService

    return AgentService()


@lru_cache
def get_overview_service():
    """获取数据概览服务。"""
    from api.services.overview_service import OverviewService

    return OverviewService()


@lru_cache
def get_report_file_service():
    """获取报告文件服务。"""
    from api.services.report_file_service import ReportFileService

    settings: ApiSettings = get_settings()
    return ReportFileService(report_dir=settings.report_dir)
