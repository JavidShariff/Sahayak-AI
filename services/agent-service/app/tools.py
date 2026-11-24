def check_availability(day: str, service: str) -> dict:
    slots = {
        "saturday": ["5:30 PM", "6:15 PM"],
        "monday": ["10:00 AM", "11:30 AM"],
    }
    return {
        "day": day,
        "service": service,
        "free_slots": slots.get(day.lower(), []),
    }


CHECK_AVAILABILITY_DEFINITION = {
    "name": "check_availability",
    "description": (
        "Check which appointment slots are free on a given day for a clinic "
        "service. Use this when the customer asks if a day or time is "
        "available. Do not use it to book an appointment."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "day": {
                "type": "string",
                "description": "Day of the week, like 'Saturday'.",
            },
            "service": {
                "type": "string",
                "description": "Clinic service, like 'root canal consultation'.",
            },
        },
        "required": ["day", "service"],
    },
}