import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.characters.expression_parser import ExpressionParser
from app.characters.service import (
    character_service,
    CharacterNotFoundError
)

from app.inference.base import InferenceProvider, InferenceError
from app.inference.llama_cpp import LlamaCppProvider

from app.schemas.chat import ChatRequest, ChatResponse

from starlette.concurrency import run_in_threadpool

from app.database.session import SessionLocal

from app.conversations.service import (
    conversation_service,
    ConversationNotFoundError
)

from app.schemas.chat import (
    ChatMessage,
    ConversationChatRequest
)

import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)

provider: InferenceProvider = LlamaCppProvider()


def get_character_or_404(character_id: str):

    try:
        return character_service.get_character(character_id)

    except CharacterNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Character not found."
        ) from exc


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):

    character = get_character_or_404(request.character_id)

    messages = character_service.prepare_messages(
        character,
        request.messages,
        include_expression=False
    )

    try:
        return await provider.chat(messages)

    except InferenceError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc


@router.post("/stream")
async def stream_chat(request: ChatRequest):

    character = get_character_or_404(request.character_id)

    messages = character_service.prepare_messages(
        character,
        request.messages
    )

    parser = ExpressionParser(
        allowed_expressions=set(character.expressions),
        default_expression=character.default_expression
    )

    async def generate():

        try:
            async for token in provider.stream_chat(messages):

                expression, content = parser.feed(token)

                if expression is not None:
                    yield json.dumps({
                        "type": "expression",
                        "content": expression
                    }) + "\n"

                if content:
                    yield json.dumps({
                        "type": "token",
                        "content": content
                    }) + "\n"

            expression, content = parser.flush()

            if expression is not None:
                logger.info(
                    "Character %s selected expression: %s",
                    character.id,
                    expression
                )

                yield json.dumps({
                    "type": "expression",
                    "content": expression
                }) + "\n"

            if content:
                yield json.dumps({
                    "type": "token",
                    "content": content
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

@router.post("/conversations/{conversation_id}/stream")
async def stream_conversation(
    conversation_id: str,
    request: ConversationChatRequest
):

    content = request.content.strip()

    if not content:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty."
        )

    def load_conversation():

        with SessionLocal() as db:

            conversation = conversation_service.get(
                db,
                conversation_id
            )

            history = [
                ChatMessage(
                    role=message.role,
                    content=message.content
                )
                for message in conversation.messages
            ]

            return conversation.character_id, history

    try:

        character_id, history = await run_in_threadpool(
            load_conversation
        )

    except ConversationNotFoundError as exc:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        ) from exc

    character = get_character_or_404(
        character_id
    )

    messages = character_service.prepare_messages(
        character,
        [
            *history,
            ChatMessage(
                role="user",
                content=content
            )
        ]
    )

    parser = ExpressionParser(
        allowed_expressions=set(character.expressions),
        default_expression=character.default_expression
    )

    def save_exchange(assistant_content, expression):

        with SessionLocal() as db:

            conversation_service.add_exchange(
                db,
                conversation_id,
                content,
                assistant_content,
                expression
            )

    async def generate():

        assistant_content = ""
        active_expression = character.default_expression

        try:

            async for token in provider.stream_chat(messages):

                expression, dialogue = parser.feed(token)

                if expression is not None:

                    active_expression = expression

                    yield json.dumps({
                        "type": "expression",
                        "content": expression
                    }) + "\n"

                if dialogue:

                    assistant_content += dialogue

                    yield json.dumps({
                        "type": "token",
                        "content": dialogue
                    }) + "\n"

            expression, dialogue = parser.flush()

            if expression is not None:

                active_expression = expression

                yield json.dumps({
                    "type": "expression",
                    "content": expression
                }) + "\n"

            if dialogue:

                assistant_content += dialogue

                yield json.dumps({
                    "type": "token",
                    "content": dialogue
                }) + "\n"

            if not assistant_content.strip():

                raise InferenceError(
                    "The model returned no final response."
                )

            await run_in_threadpool(
                save_exchange,
                assistant_content.strip(),
                active_expression
            )

            yield json.dumps({
                "type": "done"
            }) + "\n"

        except InferenceError as exc:

            yield json.dumps({
                "type": "error",
                "content": str(exc)
            }) + "\n"

        except Exception:

            yield json.dumps({
                "type": "error",
                "content": "Could not complete the conversation."
            }) + "\n"

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )