import streamlit as st
from agent.react_agent import ReactAgent
from utils.paths import get_abs_path
from utils.before_tools_handler import city_name_mapping, city_english_name_mapping, state_name_mapping
from datetime import datetime
import os
import pandas as pd
import time

# 页面基础配置
# 必须放在其它 Streamlit 页面组件之前执行
st.set_page_config(
    page_title="美国租金数据分析工作台",
    layout="wide"
)

# 报告保存目录
# 用户明确要求生成报告时，将最终生成的 Markdown报告保存到该目录中
REPORT_DIR = get_abs_path("download_report")
os.makedirs(REPORT_DIR, exist_ok=True)
DATA_PATH = get_abs_path("data/rent_long.csv")


@st.cache_data
def load_data_overview():
    """
    加载数据概览信息
    用于顶部指标卡和侧边栏说明，不参与 Agent 推理
    """
    try:
        df = pd.read_csv(DATA_PATH, usecols=["region_name", "region_type", "state_name", "date", "rent"])
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

        msa_df = df[df["region_type"] == "msa"].copy()
        total_record_count = len(df)
        rent_missing_count = df["rent"].isna().sum()
        rent_missing_rate = rent_missing_count / total_record_count * 100 if total_record_count else 0

        return {
            "start_date": df["date"].min().strftime("%Y-%m-%d"),
            "end_date": df["date"].max().strftime("%Y-%m-%d"),
            "msa_count": msa_df["region_name"].nunique(),
            "state_count": msa_df["state_name"].dropna().nunique(),
            "missing_rate": f"{rent_missing_rate:.2f}%",
            "record_count": f"{total_record_count:,}"
        }

    except Exception:
        return {
            "start_date": "未知",
            "end_date": "未知",
            "msa_count": "未知",
            "state_count": "未知",
            "missing_rate": "未知",
            "record_count": "未知"
        }


def load_page_style():
    """
    加载页面样式
    """
    st.markdown(
        """
        <style>
        :root {
            --rent-bg: #f6f7f5;
            --rent-panel: #ffffff;
            --rent-ink: #26312f;
            --rent-muted: #68746f;
            --rent-line: #d8ded8;
            --rent-accent: #0f766e;
            --rent-warn: #9f3a2f;
        }

        .stApp {
            background: var(--rent-bg);
            color: var(--rent-ink);
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1180px;
        }

        section[data-testid="stSidebar"] {
            background: #eef2ef;
            border-right: 1px solid var(--rent-line);
        }

        .rent-hero {
            border: 1px solid var(--rent-line);
            border-radius: 8px;
            background: linear-gradient(135deg, #ffffff 0%, #f1f5f2 62%, #e8f0ed 100%);
            padding: 1.4rem 1.5rem;
            margin-bottom: 1rem;
        }

        .rent-eyebrow {
            color: var(--rent-accent);
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0;
            text-transform: uppercase;
            margin-bottom: 0.3rem;
        }

        .rent-title {
            color: var(--rent-ink);
            font-size: 2rem;
            font-weight: 760;
            line-height: 1.2;
            margin: 0;
        }

        .rent-subtitle {
            color: var(--rent-muted);
            font-size: 1rem;
            line-height: 1.7;
            margin-top: 0.65rem;
            max-width: 820px;
        }

        .rent-metric {
            border: 1px solid var(--rent-line);
            border-radius: 8px;
            background: var(--rent-panel);
            padding: 0.9rem 1rem;
            min-height: 86px;
        }

        .rent-metric-label {
            color: var(--rent-muted);
            font-size: 0.78rem;
            margin-bottom: 0.35rem;
        }

        .rent-metric-value {
            color: var(--rent-ink);
            font-size: 1.18rem;
            font-weight: 720;
        }

        .rent-section-label {
            color: var(--rent-ink);
            font-size: 0.95rem;
            font-weight: 720;
            margin: 1.1rem 0 0.4rem 0;
        }

        .rent-note {
            color: var(--rent-muted);
            font-size: 0.88rem;
            line-height: 1.6;
        }

        div[data-testid="stChatMessage"] {
            border-radius: 8px;
            border: 1px solid rgba(216, 222, 216, 0.8);
            background: rgba(255, 255, 255, 0.78);
        }

        .stDownloadButton button {
            border-radius: 8px;
            border: 1px solid var(--rent-accent);
            color: var(--rent-accent);
            background: #ffffff;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


def clean_report_file_name(file_name: str):
    """
    清洗报告文件名
    Windows 文件名不能包含 \\ / : * ? " < > | 这些字符
    这里用双反斜杠表示 Windows 路径中的反斜杠，避免 Python 将它识别为转义字符
    """
    invalid_chars = '\\/:*?"<>|'

    for char in invalid_chars:
        file_name = file_name.replace(char, "_")

    file_name = file_name.strip()

    # 文件名太长会影响查看，也可能触发路径过长问题，所以只保留前40个字符
    if len(file_name) > 40:
        file_name = file_name[:40]

    if not file_name:
        file_name = "rent_report"

    return file_name


def extract_report_subject(prompt: str):
    """
    从用户问题中提取报告分析对象
    优先级：
    1. 城市，例如 休斯顿、洛杉矶、Houston, TX
    2. 全美，例如 全美、美国整体、United States
    3. 州，例如 加州、德州
    4. 如果都识别不到，使用默认名称 租金
    """
    prompt_lower = prompt.lower()

    # 优先识别中文城市名称
    # 按长度倒序匹配，避免短词先命中影响更长的地名
    chinese_city_names = sorted(
        [
            city_name for city_name, english_name in city_name_mapping.items()
            if english_name != "United States"
        ],
        key=len,
        reverse=True
    )
    for city_name in chinese_city_names:
        if city_name in prompt:
            return city_name

    # 再识别英文城市名称
    # 如果英文城市在映射中有中文名，则用中文名命名；否则使用英文城市名
    english_city_names = sorted(
        [
            city_name for city_name in city_english_name_mapping.keys()
            if city_name != "United States"
        ],
        key=len,
        reverse=True
    )
    for city_name in english_city_names:
        if city_name.lower() in prompt_lower:
            return city_english_name_mapping.get(city_name, city_name)

    # 识别全美 / 美国整体
    # 放在城市后面，是为了避免“洛杉矶和美国整体对比报告”被命名成 全美分析报告
    us_keywords = ["全美", "美国", "美国整体", "美国全国", "全国", "united states", "u.s.", "us"]
    for keyword in us_keywords:
        if keyword.lower() in prompt_lower:
            return "全美"

    # 识别州名，例如 加州、德州、纽约州
    state_names = sorted(state_name_mapping.keys(), key=len, reverse=True)
    for state_name in state_names:
        if state_name in prompt:
            return state_name

    return "租金"


def build_report_file_name(prompt: str):
    """
    生成 Markdown 报告文件名
    使用“分析对象 + 分析报告 + 年月日”命名，让文件名更规范
    """
    report_subject = extract_report_subject(prompt)
    clean_name = clean_report_file_name(f"{report_subject}分析报告")
    date_text = datetime.now().strftime("%Y%m%d")

    return f"{clean_name}_{date_text}.md"


def get_available_report_file_path(report_file_name: str):
    """
    获取可用的报告文件路径
    如果同名报告已经存在，则自动追加 _1、_2 等序号，避免覆盖旧报告
    """
    report_file_path = os.path.join(REPORT_DIR, report_file_name)

    if not os.path.exists(report_file_path):
        return report_file_path, report_file_name

    file_name_without_ext, file_ext = os.path.splitext(report_file_name)
    counter = 1

    while True:
        new_report_file_name = f"{file_name_without_ext}_{counter}{file_ext}"
        new_report_file_path = os.path.join(REPORT_DIR, new_report_file_name)

        if not os.path.exists(new_report_file_path):
            return new_report_file_path, new_report_file_name

        counter += 1


def save_report_file(report_content: str, prompt: str):
    """
    将报告内容保存为 Markdown 文件
    :param report_content: 报告正文
    :param prompt: 用户问题，用于生成更清晰的报告文件名
    :return: 报告文件路径、报告文件名
    """
    report_file_name = build_report_file_name(prompt)
    report_file_path, report_file_name = get_available_report_file_path(report_file_name)

    with open(report_file_path, "w", encoding="utf-8") as f:
        f.write(report_content)

    return report_file_path, report_file_name

def show_report_download_button(report_content: str, report_file_name: str, button_key: str):
    """
    展示 Markdown 报告下载按钮
    只在报告类回答下展示，普通问答不展示下载按钮
    """
    st.download_button(
        label="下载 Markdown 报告",
        data=report_content,
        file_name=report_file_name,
        mime="text/markdown",
        key=button_key
    )

def show_metric_card(label: str, value: str):
    """
    展示顶部指标卡
    """
    st.markdown(
        f"""
        <div class="rent-metric">
            <div class="rent-metric-label">{label}</div>
            <div class="rent-metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

def show_sidebar(data_overview: dict):
    """
    展示侧边栏
    侧边栏只放稳定信息：数据边界、口径说明、示例问题和报告说明
    """
    with st.sidebar:
        st.markdown("### 数据边界")
        st.markdown(
            f"""
            <div class="rent-note">
            时间范围：{data_overview["start_date"]} 至 {data_overview["end_date"]}<br>
            MSA数量：{data_overview["msa_count"]}<br>
            覆盖州数：{data_overview["state_count"]}<br>
            
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("### 口径说明")
        st.markdown(
            """
            <div class="rent-note">
            rent 表示月度租金水平。城市类分析默认使用 MSA 口径，
            United States 单独作为美国整体基准。缺失值不插值、不填充。
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("### 示例问题")
        st.markdown(
            """
            - 洛杉矶2024年6月租金是多少？
            - 纽约2015到2025租金走势如何？
            - 2024年6月租金最高的前10个城市有哪些？
            - 2020到2025哪些城市租金涨幅最大？
            - 生成一份全美租金分析报告
            """
        )

        st.markdown("### 报告导出")
        st.markdown(
            """
            <div class="rent-note">
            当问题中明确包含报告意图时，会生成 Markdown 报告，
            并在回答下方提供下载按钮。
            </div>
            """,
            unsafe_allow_html=True
        )

# 加载页面样式和数据概览
load_page_style()
data_overview = load_data_overview()
show_sidebar(data_overview)

# 现在改为工作台式顶部区域，让页面进入时先展示项目定位和数据边界
st.markdown(
    """
    <section class="rent-hero">
        <div class="rent-eyebrow">Rental Market Research Workspace</div>
        <h1 class="rent-title">美国租金数据分析</h1>
        <div class="rent-subtitle">
        面向美国 MSA 租金数据的分析助手，支持月度查询、城市趋势、排行、涨幅、全美对比、RAG 背景解释和 Markdown 报告导出。
        </div>
    </section>
    """,
    unsafe_allow_html=True
)

metric_col_1, metric_col_2, metric_col_3 = st.columns(3)
with metric_col_1:
    show_metric_card("数据范围", f"{data_overview['start_date']} 至 {data_overview['end_date']}")
with metric_col_2:
    show_metric_card("MSA覆盖", f"{data_overview['msa_count']} 个")
with metric_col_3:
    show_metric_card("报告导出", "Markdown")

st.markdown('<div class="rent-section-label">对话分析</div>', unsafe_allow_html=True)
st.divider()

if "agent" not in st.session_state:
    st.session_state["agent"] = ReactAgent()

if "message" not in st.session_state:
    st.session_state["message"] = []

# 渲染历史消息
# 普通消息只展示内容；报告消息额外展示下载按钮
for index, mes in enumerate(st.session_state["message"]):
    with st.chat_message(mes["role"]):
        st.write(mes["content"])

        if mes.get("is_report", False):
            show_report_download_button(
                mes["content"],
                mes.get("report_file_name", "rent_report.md"),
                f"download_report_{index}"
            )

# 用户输入提示词
prompt = st.chat_input("请输入您的问题？")

if prompt:
    st.chat_message("user").write(prompt)
    st.session_state["message"].append({"role": "user", "content": prompt})

    response_message = []
    is_report = st.session_state["agent"].is_report_request(prompt)

    with st.spinner("思考中..."):
        res_stream = st.session_state["agent"].excute_stream(prompt)

        def capture(generator, cache_list):
            for chunk in generator:
                cache_list.append(chunk)
                for i in chunk:
                    time.sleep(0.01)
                    yield i

        st.chat_message("assistant").write_stream(capture(res_stream, response_message))
        assistant_content = "".join(response_message).strip()
        assistant_message = {
            "role": "assistant",
            "content": assistant_content,
            "is_report": is_report
        }

        if is_report:
            report_file_path, report_file_name = save_report_file(assistant_content, prompt)
            assistant_message["report_file_path"] = report_file_path
            assistant_message["report_file_name"] = report_file_name

        st.session_state["message"].append(assistant_message)
        st.rerun()
