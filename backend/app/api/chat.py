from fastapi import APIRouter, HTTPException

from app.inference.base import InferenceProvider, InferenceError
from app.inference.llama_cpp import LlamaCppProvider
from app.schemas.chat import ChatRequest, ChatResponse
import json
from fastapi.responses import StreamingResponse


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

@router.post("/stream")
async def stream_chat(request: ChatRequest):

    async def generate():

        try:
            async for token in provider.stream_chat(
                request.messages
            ):
                yield json.dumps({
                    "type": "token",
                    "content": token
                }) + "\n"

            yield json.dumps({
                "type": "done"
            }) + "\n"

        except InferenceError as exc:
            yield json.dumps({
                "type": "error",
                "content": str(exc)
            }) + "\n"

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )