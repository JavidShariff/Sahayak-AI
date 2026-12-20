import utils.session
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.agent_core.memory import add_turn, get_history
from contextlib import asynccontextmanager
from app import db
from app.gemini import ask_gemini_async
from app.tools import (
    PENDING_BOOKINGS,
    READ_TOOLS,
    confirm_pending_booking,
    make_customer_tools,
)
from app.agent_core.slots import clear_slots
from app.agent_core.replies import friendly_reply
from app.agent_core.state import AgentStopped

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s | %(message)s",
)
logging.getLogger("app").setLevel(logging.DEBUG)

@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield

app = FastAPI(
    title="Sahayak AI Agent Service",
    description="AI agent service for Sahayak AI",
    version="0.1.0",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    message: str


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "agent-service"
    }


YES_WORDS = {"yes", "y", "ok", "okay", "confirm", "haan", "aama", "ama"}
NO_WORDS = {"no", "n", "nope", "cancel", "illa"}


class ChatRequest(BaseModel):
    message: str
    phone: str = Field(min_length=10, max_length=15)


def confirmation_reply(result: dict) -> str:
    if result["ok"]:
        booking = result["booking"]
        return (
            f"Booked: {booking['day']} {booking['time']} for "
            f"{booking['service']}. See you, {booking['patient_name']}!"
        )
    if result["error_code"] == "SLOT_TAKEN":
        return "Sorry, that slot was just taken. Please choose another time."
    return "I could not find a booking to confirm. What would you like to book?"


@app.post("/chat")
async def chat(request: ChatRequest):
    answer = request.message.strip().lower()

    if request.phone in PENDING_BOOKINGS:
        if answer in YES_WORDS:
            result = confirm_pending_booking(request.phone)
            return {"reply": confirmation_reply(result)}
        if answer in NO_WORDS:
            PENDING_BOOKINGS.pop(request.phone, None)
            clear_slots(request.phone)
            return {"reply": "Okay, I have not booked anything. How else can I help?"}

    tools = READ_TOOLS + make_customer_tools(request.phone)
    try:
        reply = await ask_gemini_async(request.message, tools=tools,history=get_history(request.phone),)
    except AgentStopped as stopped:
        return {"reply": friendly_reply(stopped.stop_reason), "needs_human": True}
    except Exception:
        logging.getLogger(__name__).exception("chat failed")
        raise HTTPException(
            status_code=502,
            detail="The AI model is unavailable. Please try again.",
        )
    add_turn(request.phone, request.message, reply)
    return {"reply": reply}
 