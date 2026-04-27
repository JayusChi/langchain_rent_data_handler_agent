from datetime import datetime
from pathlib import Path

from api.core.exceptions import ServiceError
from utils.before_tools_handler import (
    city_english_name_mapping,
    city_name_mapping,
    state_name_mapping,
)
from utils.paths import get_abs_path


class ReportFileService:
    """处理报告文件命名和保存。"""

    def __init__(self, report_dir: str | None = None):
        self.report_dir = Path(report_dir or get_abs_path("download_report"))
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def clean_report_file_name(self, file_name: str) -> str:
        """清洗 Windows 文件名非法字符。"""
        invalid_chars = '\\/:*?"<>|'

        for char in invalid_chars:
            file_name = file_name.replace(char, "_")

        file_name = file_name.strip()

        if len(file_name) > 40:
            file_name = file_name[:40]

        return file_name or "rent_report"

    def extract_report_subject(self, query: str) -> str:
        """从用户问题里尽量抽取一个更适合作为文件名的分析对象。"""
        query_lower = query.lower()

        chinese_city_names = sorted(
            [
                city_name
                for city_name, english_name in city_name_mapping.items()
                if english_name != "United States"
            ],
            key=len,
            reverse=True,
        )
        for city_name in chinese_city_names:
            if city_name in query:
                return city_name

        english_city_names = sorted(
            [
                city_name
                for city_name in city_english_name_mapping.keys()
                if city_name != "United States"
            ],
            key=len,
            reverse=True,
        )
        for city_name in english_city_names:
            if city_name.lower() in query_lower:
                return city_english_name_mapping.get(city_name, city_name)

        us_keywords = [
            "全美",
            "美国",
            "美国整体",
            "美国全国",
            "全国",
            "united states",
            "u.s.",
            "us",
        ]
        for keyword in us_keywords:
            if keyword.lower() in query_lower:
                return "全美"

        state_names = sorted(state_name_mapping.keys(), key=len, reverse=True)
        for state_name in state_names:
            if state_name in query:
                return state_name

        return "租金"

    def build_report_file_name(self, query: str) -> str:
        """生成报告文件名。"""
        report_subject = self.extract_report_subject(query)
        clean_name = self.clean_report_file_name(f"{report_subject}分析报告")
        date_text = datetime.now().strftime("%Y%m%d")
        return f"{clean_name}_{date_text}.md"

    def get_available_report_file_path(self, report_file_name: str) -> tuple[Path, str]:
        """如果重名则自动追加序号，避免覆盖已有报告。"""
        report_file_path = self.report_dir / report_file_name

        if not report_file_path.exists():
            return report_file_path, report_file_name

        file_name_without_ext = report_file_path.stem
        file_ext = report_file_path.suffix
        counter = 1

        while True:
            new_report_file_name = f"{file_name_without_ext}_{counter}{file_ext}"
            new_report_file_path = self.report_dir / new_report_file_name

            if not new_report_file_path.exists():
                return new_report_file_path, new_report_file_name

            counter += 1

    def save_report(self, report_content: str, query: str) -> dict:
        """保存 Markdown 报告，并返回文件路径信息。"""
        if not report_content.strip():
            raise ServiceError(
                error_code="empty_report_content",
                error_message="报告内容为空，无法保存文件。",
                status_code=400,
            )

        report_file_name = self.build_report_file_name(query)
        report_file_path, report_file_name = self.get_available_report_file_path(report_file_name)

        try:
            report_file_path.write_text(report_content, encoding="utf-8")
        except Exception as exc:
            raise ServiceError(
                error_code="report_save_failed",
                error_message=f"报告保存失败：{str(exc)}",
                status_code=500,
            ) from exc

        return {
            "report_file_path": str(report_file_path),
            "report_file_name": report_file_name,
        }
