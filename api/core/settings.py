from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from utils.paths import get_abs_path


class ApiSettings(BaseSettings):
    """FastAPI 层的基础配置。"""

    app_name: str = Field(default="rent-analysis-api", description="API 服务名称")
    app_version: str = Field(default="0.1.0", description="API 服务版本")
    app_description: str = Field(
        default="基于 LangChain 的美国租金数据分析 Agent FastAPI 服务",
        description="API 服务描述",
    )

    host: str = Field(default="127.0.0.1", description="本地启动绑定地址")
    port: int = Field(default=8000, description="本地启动端口")

    data_path: str = Field(default_factory=lambda: get_abs_path("data/rent_long.csv"))
    chroma_path: str = Field(default_factory=lambda: get_abs_path("chroma_db"))
    prompt_config_path: str = Field(default_factory=lambda: get_abs_path("config/prompts.yml"))
    report_dir: str = Field(default_factory=lambda: get_abs_path("download_report"))

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> ApiSettings:
    """缓存配置对象，避免每次请求重复读取。"""
    return ApiSettings()
