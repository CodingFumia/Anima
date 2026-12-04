from fastapi import APIRouter, HTTPException

from app.inference.base import InferenceProvider, InferenceError
from app.inference.llama_cpp import LlamaCppProvider
from app.schemas.chat import ChatRequest, ChatResponse


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)

provider: InferenceProvider = LlamaCppProvider()


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        return await provider.chat(request.messages)

    except InferenceError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc