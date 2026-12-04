from fastapi import FastAPI

app = FastAPI(
    title="Anima API",
    description="Local AI Companion Platform",
    version="0.1.0",
    telemetry={
        "tracing": False,
        "metrics": False,
        "logs": False
    }
)


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "application": "Anima",
        "version": "0.1.0"
    }