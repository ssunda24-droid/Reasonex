"""POST /v1/chat/completions: ask a question."""

from fastapi import APIRouter, BackgroundTasks, Request

from app.contracts.schemas import ChatRequest, ChatResponse

router = APIRouter()


@router.post("/v1/chat/completions")
def ask_question(
    body: ChatRequest, request: Request, after_reply: BackgroundTasks
) -> ChatResponse:
    return request.app.state.chat_gateway.answer(body.question, after_reply.add_task)
