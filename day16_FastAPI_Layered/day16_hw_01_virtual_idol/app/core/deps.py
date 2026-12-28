import logging
from typing import Annotated

from fastapi import Depends
from langchain_core.language_models import BaseChatModel
from langchain_upstage import ChatUpstage

from app.agents.idol_agent import Agent, build_agent
from app.core.config import settings

logger = logging.getLogger(__name__)


def get_llm() -> BaseChatModel | None:
    if not settings.upstage_api_key:
        logger.warning("UPSTAGE_API_KEY 설정이 없어 대화 모델을 사용할 수 없습니다.")
        return None
    return ChatUpstage(
        model=settings.answer_model,
        api_key=settings.upstage_api_key,
        base_url="https://api.upstage.ai/v1",
        temperature=0,
        timeout=35,
        max_retries=1,
    )


LLMDep = Annotated[BaseChatModel | None, Depends(get_llm, scope="lifespan")]


def get_agent(llm: LLMDep) -> Agent | None:
    if llm is None:
        return None
    logger.info(
        "공통 아이돌 에이전트 준비 (요청당 모델 호출 최대 %d회)",
        settings.model_call_limit,
    )
    return build_agent(llm, settings.model_call_limit)


AgentDep = Annotated[Agent | None, Depends(get_agent, scope="lifespan")]
