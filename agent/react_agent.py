from langchain.agents import create_agent
from langchain_core.messages import AIMessage
from model.factory import chat_model
from utils.prompt_loader import load_system_prompt, load_report_prompt
from agent.tools.rent_analysis_tools import (rag_summarize, monthly_rent_ranking, city_month_rent, city_rent_trend, city_vs_us_comparison,
                                            state_avg_rent_ranking, state_city_rent_ranking, annual_avg_rent_ranking, rent_growth_ranking,
                                            data_coverage_query
)
from agent.tools.middleware import monitor_tool, log_before_model

class ReactAgent:
    def __init__(self):
        self.tools = [rag_summarize, monthly_rent_ranking, city_month_rent, city_rent_trend, city_vs_us_comparison,
                    state_avg_rent_ranking, state_city_rent_ranking, annual_avg_rent_ranking, rent_growth_ranking,
                    data_coverage_query]

        self.middlewares = [monitor_tool, log_before_model]

        # 普通 Agent：负责常规租金问答、数据查询、趋势分析和背景解释。
        self.agent = create_agent(
            model = chat_model,
            system_prompt = load_system_prompt(),
            tools = self.tools,
            middleware = self.middlewares
        )

        # 报告 Agent：只在用户明确要求“报告/研究报告/完整分析”等场景时使用。
        self.report_agent = create_agent(
            model = chat_model,
            system_prompt = load_report_prompt(),
            tools = self.tools,
            middleware = self.middlewares
        )

    def is_report_request(self, query: str) -> bool:
        """
        判断用户是否明确要求生成报告。
        这里先使用简单关键词判断，便于控制和调试；后续如果场景复杂，
        可以再升级为更精细的意图识别工具或轻量分类器。
        """
        report_keywords = [
            "生成报告",
            "写一份报告",
            "分析报告",
            "研究报告",
            "完整报告",
            "完整分析",
            "输出报告",
            "导出报告",
            "租金报告",
            "报告",
            "研究分析",
            "markdown",
            "report",
        ]

        query_lower = query.lower()
        return any(keyword.lower() in query_lower for keyword in report_keywords)

    def excute_stream(self, query: str):
        input_dict = {
            "messages": [
                {"role": "user", "content": query},
            ]
        }

        final_answer = ""
        # 根据用户意图显式选择 Agent：
        # 1. 普通问题走 main_prompt 对应的 self.agent。
        # 2. 报告问题走 report_prompt 对应的 self.report_agent。
        current_agent = self.report_agent if self.is_report_request(query) else self.agent

        for chunk in current_agent.stream(
                input_dict,
                stream_mode="values"
        ):
            latest_message = chunk["messages"][-1]

            # 处理策略：
            # 1. 只接收 AIMessage，过滤掉用户消息和工具消息。
            # 2. 如果 AIMessage 只是为了发起工具调用，通常会带有 tool_calls，此时也不展示。
            # 3. 循环过程中只缓存最终回答，不立即 yield，避免把中间步骤输出到聊天主区域。
            if not isinstance(latest_message, AIMessage):
                continue

            if getattr(latest_message, "tool_calls", None):
                continue

            if latest_message.content:
                final_answer = latest_message.content.strip()

        # Agent 执行结束后，只把最终整理后的 AI 回答输出给前端。
        # app.py 里仍然沿用 write_stream，所以最终答案仍会有打字机式展示效果。
        if final_answer:
            yield final_answer + "\n"
        else:
            yield "本次没有生成有效回答，请稍后重试或换一种问法。\n"

if __name__ == '__main__':
    agent = ReactAgent()
    for chunk in agent.excute_stream("在加州，参考一下2025年的租金。我打算2026年在加州租房子，你更推荐哪个城市？为什么？"):
        print(chunk, end="")
