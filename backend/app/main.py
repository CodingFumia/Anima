from fastapi import FastAPI
from app.api.chat import router as chat_router
from app.api.characters import router as character_router
from app.api.conversations import router as conversation_router
from app.api.profile import router as profile_router

VERSION = "0.5.0"

app = FastAPI(
    title="Anima API",
    description="Local AI Companion Platform",
    version=VERSION,
    telemetry={
        "tracing": False,
        "metrics": False,
        "logs": False
    }
)
app.include_router(chat_router)
app.include_router(character_router)
app.include_router(conversation_router)
app.include_router(profile_router)

@app.get("/api/health")
def health():
    return {
        "status": "online",
        "application": "Anima",
        "version": VERSION
    }
