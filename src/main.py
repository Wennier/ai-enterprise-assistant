import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .llm_client import LLMClient
from .logging_config import setup_logging
from .schemas import ChatRequest, ChatResponse

setup_logging()
settings = get_settings()
app = FastAPI(title="AI 企业知识助手", version="0.1.0")
llm_client = LLMClient(settings)

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
app.mount("/web", StaticFiles(directory=WEB_DIR), name="web")


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "mock_mode": settings.llm_mock_mode,
        "model": settings.llm_model if not settings.llm_mock_mode else "mock-local",
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        result = await llm_client.chat(request.messages, request.session_id)
        return ChatResponse(**result)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    async def event_generator():
        try:
            async for chunk in llm_client.stream_chat(request.messages, request.session_id):
                payload = json.dumps(chunk, ensure_ascii=False)
                if "usage" in chunk:
                    yield f"event: usage\ndata: {payload}\n\n"
                else:
                    yield f"data: {payload}\n\n"
            yield "data: [DONE]\n\n"
        except RuntimeError as exc:
            payload = json.dumps({"error": str(exc)}, ensure_ascii=False)
            yield f"event: error\ndata: {payload}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/")
async def index() -> dict:
    return {"message": "AI 企业知识助手 API 已启动", "web": "/web/index.html", "docs": "/docs"}
