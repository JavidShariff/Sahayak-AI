STOP_REPLIES = {
    "budget_exceeded": (
        "Sorry, this is taking longer than expected. "
        "Our clinic team will reply to you shortly."
    ),
    "max_iterations": (
        "Sorry, I could not finish that on my own. "
        "Our clinic team will reply to you shortly."
    ),
    "timeout": (
        "Sorry, this is taking too long. "
        "Our clinic team will reply to you shortly."
    ),
    "unsafe_reply": (
        "I can't advise on medicines or doses. The doctor will guide you "
        "during your visit. Our clinic team will contact you shortly."
    ),
}

DEFAULT_STOP_REPLY = "Sorry, something went wrong. Our clinic team will help you shortly."


def friendly_reply(stop_reason: str) -> str:
    return STOP_REPLIES.get(stop_reason, DEFAULT_STOP_REPLY)