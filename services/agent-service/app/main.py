from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.gemini import ask_gemini

app = FastAPI(
    title="Sahayak AI Agent Service",
    description="AI agent service for Sahayak AI",
    version="0.1.0",
)


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "agent-service"
    }


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        reply = ask_gemini(request.message)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="The AI model is unavailable. Please try again.",
        )
    return {"reply": reply}