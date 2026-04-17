from typing import Callable, Any
from langchain.agents import AgentState
from langchain.agents.middleware import wrap_tool_call, before_model
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command
from utils.logger_handler import logger

@wrap_tool_call
def monitor_tool(
        # 请求的数据封装
        request: ToolCallRequest,
        # 执行的函数本身
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
) -> ToolMessage | Command:           # 工具执行的监控
    logger.info(f"[monitor_tool]执行工具：{request.tool_call['name']}")
    logger.info(f"[monitor_tool]工具参数：{request.tool_call['args']}")

    try:
        result = handler(request)
        logger.info(f"[monitor_tool]工具{request.tool_call['name']}执行成功")

        # 原来的报告模式切换逻辑依赖一个名为 fill_context_for_report 的工具。
        # 当前项目并没有注册这个工具，因此这段逻辑不会真正触发。
        # 现在报告模式由 ReactAgent.is_report_request 显式路由到 report_agent。
        #
        # if request.tool_call['name'] == 'fill_context_for_report':
        #     logger.info(f"[tool monitor]fill_context_for_report工具被调用，注入上下文 report=True")
        #     request.runtime.context["report"] = True
        return result
    except Exception as e:
        logger.error(f"[monitor_tool]工具{request.tool_call['name']}执行失败，错误信息为{str(e)}")
        raise e

@before_model
def log_before_model(
        state: AgentState,         # 整个Agent的状态记录
        runtime: Runtime,          # 记录了整个执行过程的上下文信息
)-> dict[str, Any] | None:           # 在模型执行前输出日志
    logger.info(f"[log_before_model]: 即将调用模型，带有{len(state['messages'])}条消息，消息如下：")
    logger.debug(f"[log_before_model][{type(state['messages'][-1]).__name__}]: {state['messages'][-1].content.strip()}")

    return None

