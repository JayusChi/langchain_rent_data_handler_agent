import streamlit as st
import os
import time
import requests

# 页面基础配置
# 必须放在其它 Streamlit 页面组件之前执行
st.set_page_config(
    page_title="美国租金数据分析工作台",
    layout="wide"
)

# FastAPI 服务地址候选项。
# 说明：
# 1. 如果用户显式配置了环境变量 RENT_ANALYSIS_API_BASE_URL，则优先使用该地址。
# 2. 如果没有配置环境变量，则优先尝试常见本地端口 8000。
# 3. 如果 8000 不可用，再尝试我们调试时经常使用的 8001。
API_BASE_URL_ENV = os.getenv("RENT_ANALYSIS_API_BASE_URL", "").strip()
API_BASE_URL_CANDIDATES = [url for url in [API_BASE_URL_ENV, "http://127.0.0.1:8000", "http://127.0.0.1:8001"] if url]

# 统一的接口超时时间。
# 问答与报告接口会触发模型调用，因此这里不使用太短的超时。
API_TIMEOUT_SECONDS = 180


@st.cache_data(ttl=60)
def resolve_api_base_url():
    """
    自动解析当前应当连接的 FastAPI 服务地址。

    设计原因：
    1. Streamlit 页面已经改为通过 HTTP 请求调用 FastAPI。
    2. 本地开发时，FastAPI 可能运行在 8000，也可能临时运行在 8001。
    3. 为了避免每次改端口都去改前端代码，这里会自动探测可用地址。

    返回值：
        可用的 FastAPI 基础地址，例如 http://127.0.0.1:8000
    """
    for base_url in API_BASE_URL_CANDIDATES:
        try:
            response = requests.get(f"{base_url}/health", timeout=5)
            if response.ok:
                return base_url
        except requests.RequestException:
            continue

    # 如果所有探测都失败，仍返回第一个候选地址。
    # 这样在真正报错时，错误信息能明确告诉用户当前尝试连接的是哪个地址。
    return API_BASE_URL_CANDIDATES[0]


def call_fastapi(method: str, path: str, payload: dict | None = None):
    """
    统一封装 Streamlit 对 FastAPI 的调用逻辑。

    这样做的好处：
    1. 页面里不需要到处散落 requests.get / requests.post。
    2. 所有网络异常、HTTP 错误、后端错误消息都能在这里统一处理。

    参数：
        method: HTTP 方法，目前只会用到 GET 和 POST。
        path: 接口路径，例如 /chat、/reports、/metadata/overview。
        payload: POST 请求体；GET 请求时传 None 即可。

    返回值：
        FastAPI 返回的 JSON 字典。
    """
    base_url = resolve_api_base_url()
    url = f"{base_url}{path}"
    method = method.upper()

    try:
        if method == "GET":
            response = requests.get(url, timeout=API_TIMEOUT_SECONDS)
        elif method == "POST":
            response = requests.post(url, json=payload, timeout=API_TIMEOUT_SECONDS)
        else:
            raise ValueError(f"不支持的请求方法：{method}")

        # 先尝试解析 JSON，便于在后端报错时读取 error_message。
        try:
            response_data = response.json()
        except ValueError:
            response_data = None

        if not response.ok:
            if isinstance(response_data, dict):
                error_message = response_data.get("error_message") or response.text
            else:
                error_message = response.text
            raise RuntimeError(f"FastAPI 请求失败（{response.status_code}）：{error_message}")

        if not isinstance(response_data, dict):
            raise RuntimeError("FastAPI 返回的数据格式不是预期的 JSON 对象。")

        return response_data

    except requests.RequestException as exc:
        raise RuntimeError(
            f"无法连接 FastAPI 服务：{base_url}。请先启动后端服务，再刷新当前页面。"
        ) from exc


def stream_text(text: str):
    """
    将完整文本包装成逐字输出的生成器。

    FastAPI 当前返回的是完整答案，而不是流式分块结果。
    为了保留原来页面较自然的“打字机式”展示效果，
    这里把完整文本拆成字符流再交给 write_stream。
    """
    for char in text:
        time.sleep(0.01)
        yield char


@st.cache_data
def load_data_overview():
    """
    加载数据概览信息
    用于顶部指标卡和侧边栏说明，不参与 Agent 推理
    """
    try:
        # 数据概览改为通过 FastAPI 的 /metadata/overview 获取。
        # 这样页面层不再直接参与后端数据统计逻辑，前后端职责会更清晰。
        return call_fastapi("GET", "/metadata/overview")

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

    with st.spinner("思考中..."):
        try:
            # 前端统一只调用 /chat。
            # 报告意图判断、是否保存报告文件、文件名生成等逻辑都交给后端处理，
            # 这样页面层就不会再重复维护一套业务规则。
            response_data = call_fastapi(
                "POST",
                "/chat",
                {
                    "query": prompt,
                    "return_debug": False,
                }
            )
            assistant_content = response_data["answer"].strip()
            assistant_message = {
                "role": "assistant",
                "content": assistant_content,
                "is_report": bool(response_data.get("is_report", False)),
                "report_file_path": response_data.get("report_file_path"),
                "report_file_name": response_data.get("report_file_name") or "rent_report.md",
            }

            st.chat_message("assistant").write_stream(stream_text(assistant_content))
            st.session_state["message"].append(assistant_message)
            st.rerun()

        except RuntimeError as exc:
            # 将接口调用失败信息明确展示在当前对话轮次里，
            # 方便用户区分是后端未启动、接口报错还是网络连接失败。
            error_text = f"FastAPI 调用失败：{str(exc)}"
            with st.chat_message("assistant"):
                st.error(error_text)

            st.session_state["message"].append(
                {
                    "role": "assistant",
                    "content": error_text,
                    "is_report": False,
                }
            )
            st.rerun()
