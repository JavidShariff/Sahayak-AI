import utils.session
import utils.net
import utils.clients
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.gemini import ask_gemini_async
from app.tools import check_availability, get_services_and_prices

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s | %(message)s",
)
logging.getLogger("app").setLevel(logging.DEBUG)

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
async def chat(request: ChatRequest):
    try:
        reply = await ask_gemini_async(
            request.message,
            tools=[check_availability, get_services_and_prices],
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="The AI model is unavailable. Please try again.",
        )
    return {"reply": reply}