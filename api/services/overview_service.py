from pathlib import Path

import pandas as pd

from api.core.exceptions import ServiceError
from utils.paths import get_abs_path


class OverviewService:
    """提供首页和 API 共用的数据概览能力。"""

    def __init__(self, data_path: str | None = None):
        self.data_path = Path(data_path or get_abs_path("data/rent_long.csv"))

    def get_data_overview(self) -> dict:
        """读取租金长表，计算时间范围、覆盖范围和缺失情况。"""
        if not self.data_path.exists():
            raise ServiceError(
                error_code="data_file_not_found",
                error_message=f"未找到数据文件：{self.data_path}",
                status_code=500,
            )

        try:
            df = pd.read_csv(
                self.data_path,
                usecols=["region_name", "region_type", "state_name", "date", "rent"],
            )
            df["date"] = pd.to_datetime(df["date"], errors="coerce")

            msa_df = df[df["region_type"] == "msa"].copy()
            total_record_count = len(df)
            rent_missing_count = df["rent"].isna().sum()
            rent_missing_rate = (
                rent_missing_count / total_record_count * 100 if total_record_count else 0
            )

            return {
                "start_date": df["date"].min().strftime("%Y-%m-%d"),
                "end_date": df["date"].max().strftime("%Y-%m-%d"),
                "msa_count": int(msa_df["region_name"].nunique()),
                "state_count": int(msa_df["state_name"].dropna().nunique()),
                "missing_rate": f"{rent_missing_rate:.2f}%",
                "record_count": f"{total_record_count:,}",
            }
        except Exception as exc:
            raise ServiceError(
                error_code="overview_calculation_failed",
                error_message=f"数据概览计算失败：{str(exc)}",
                status_code=500,
            ) from exc
