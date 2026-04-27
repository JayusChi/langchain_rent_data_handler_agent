from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from api.core.settings import get_settings
from utils.logger_handler import logger


def collect_startup_checks() -> dict:
    """收集服务启动时的基础可用性检查结果。"""
    settings = get_settings()

    report_dir = Path(settings.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    return {
        "data_ready": Path(settings.data_path).exists(),
        "chroma_ready": Path(settings.chroma_path).exists(),
        "prompts_ready": Path(settings.prompt_config_path).exists(),
        "report_dir_ready": report_dir.exists(),
    }


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    """应用启动和关闭时的轻量资源处理。"""
    startup_checks = collect_startup_checks()
    app.state.startup_checks = startup_checks

    logger.info("[FastAPI] 服务启动，基础检查结果：%s", startup_checks)
    yield
    logger.info("[FastAPI] 服务关闭。")
