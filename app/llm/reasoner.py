from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from app.config.settings import Settings
from app.llm.prompts import REASONER_SYSTEM_PROMPT, build_context_block

REASONER_MODEL = "gpt-5.6-luna"


class ReasonerOutput(BaseModel):
    answer: str = Field(..., description="The synthesized answer to the user's question")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in the answer, from 0 to 1")


async def synthesize_answer(query: str, context: list[dict], settings: Settings) -> ReasonerOutput:
    llm = ChatOpenAI(model=REASONER_MODEL, api_key=settings.openai_api_key)
    reasoner = llm.with_structured_output(ReasonerOutput)
    context_block = build_context_block(context)

    return await reasoner.ainvoke(
        [
            {"role": "system", "content": REASONER_SYSTEM_PROMPT},
            {"role": "user", "content": f"Question: {query}\n\nContext:\n{context_block}"},
        ]
    )
