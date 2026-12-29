from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ModelCallLimitMiddleware
from langchain_core.language_models import BaseChatModel
from langgraph.graph.state import CompiledStateGraph

from app.agents.prompts import idol_prompt
from app.agents.tools import ChatContext, find_schedule, remember_fan, send_photo

Agent = CompiledStateGraph[Any, Any, Any, Any]


def build_agent(llm: BaseChatModel, run_limit: int) -> Agent:
    middleware: list[AgentMiddleware[Any, Any, Any]] = [
        idol_prompt,
        ModelCallLimitMiddleware(run_limit=run_limit, exit_behavior="error"),
    ]
    return create_agent(
        llm,
        tools=[find_schedule, remember_fan, send_photo],
        context_schema=ChatContext,
        middleware=middleware,
    )
