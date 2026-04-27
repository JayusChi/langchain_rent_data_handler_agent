import csv
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_required_project_files_exist():
    """检查项目运行所需的关键目录和文件是否存在。"""
    required_paths = [
        ROOT / "app.py",
        ROOT / "agent",
        ROOT / "rag",
        ROOT / "utils",
        ROOT / "model",
        ROOT / "config" / "rag.yml",
        ROOT / "config" / "chroma.yml",
        ROOT / "config" / "prompts.yml",
        ROOT / "data" / "rent_long.csv",
        ROOT / "prompts" / "main_prompt.txt",
        ROOT / "prompts" / "rag_summarize.txt",
        ROOT / "prompts" / "report_prompt.txt",
    ]

    missing_paths = [path for path in required_paths if not path.exists()]

    assert missing_paths == []


def test_prompt_config_points_to_existing_prompt_files():
    """检查 prompts.yml 中声明的提示词路径是否能在项目中找到。"""
    prompts_config_path = ROOT / "config" / "prompts.yml"
    prompts_config = yaml.safe_load(prompts_config_path.read_text(encoding="utf-8"))

    required_keys = {
        "main_prompt_path",
        "rag_summarize_prompt_path",
        "report_prompt_path",
    }

    assert required_keys.issubset(prompts_config.keys())

    for config_key in required_keys:
        prompt_path = ROOT / prompts_config[config_key]
        assert prompt_path.exists(), f"{config_key} 指向的文件不存在: {prompt_path}"
        assert prompt_path.read_text(encoding="utf-8").strip()


def test_rag_and_chroma_config_contains_required_keys():
    """检查 RAG 和 Chroma 配置是否包含代码运行依赖的关键字段。"""
    rag_config = yaml.safe_load((ROOT / "config" / "rag.yml").read_text(encoding="utf-8"))
    chroma_config = yaml.safe_load((ROOT / "config" / "chroma.yml").read_text(encoding="utf-8"))

    assert {"chat_model_name", "embedding_model_name"}.issubset(rag_config.keys())

    required_chroma_keys = {
        "collection_name",
        "persist_directory",
        "k",
        "data_path",
        "md5_hex_store",
        "allow_knowledge_file_type",
        "chunk_size",
        "chunk_overlap",
        "separators",
    }
    assert required_chroma_keys.issubset(chroma_config.keys())


def test_rent_long_csv_has_expected_columns_and_sample_data():
    """检查租金长表 CSV 是否包含工具函数依赖的核心字段。"""
    rent_data_path = ROOT / "data" / "rent_long.csv"
    expected_columns = {
        "region_id",
        "size_rank",
        "region_name",
        "region_type",
        "state_name",
        "date",
        "year",
        "month",
        "rent",
    }

    with rent_data_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        assert reader.fieldnames is not None
        assert expected_columns.issubset(set(reader.fieldnames))

        first_row = next(reader)
        assert first_row["region_name"]
        assert first_row["region_type"]
        assert first_row["date"]
        assert first_row["year"].isdigit()
        assert first_row["month"].isdigit()


def test_env_example_documents_required_model_key():
    """检查环境变量示例文件是否写明模型调用需要的密钥名称。"""
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")

    assert "DASHSCOPE_API_KEY=your_dashscope_api_key_here" in env_example
    assert "真实 Key" in env_example


def test_vscode_settings_use_project_virtual_environment():
    """检查 VSCode 和 Code Runner 是否指向当前项目的 .venv 解释器。"""
    settings_path = ROOT / ".vscode" / "settings.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8"))

    expected_python = "${workspaceFolder}\\.venv\\Scripts\\python.exe"

    assert settings["python.defaultInterpreterPath"] == expected_python
    assert settings["python.terminal.activateEnvironment"] is True
    assert settings["python.testing.pytestEnabled"] is True
    assert settings["python.testing.pytestArgs"] == ["tests"]
    assert expected_python in settings["code-runner.executorMap"]["python"]
