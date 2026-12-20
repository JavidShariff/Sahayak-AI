from app.agent_core.slots import update_slots


def make_slot_tools(phone: str) -> list:
    """Build the form-filling tool for ONE phone number."""

    def save_booking_details(
        service: str = "",
        day: str = "",
        time: str = "",
        patient_name: str = "",
    ) -> dict:
        """Save booking details the customer has told us in this chat.

        Use this whenever the customer gives the service, day, time or their
        name, even if they give only one of them. Pass only what the customer
        actually said; leave the rest empty. Never guess or invent a value.
        Do not use this to book: it only saves the details. The result lists
        which details are still missing, so ask the customer only for those.
        """
        form = update_slots(
            phone,
            service=service,
            day=day,
            time=time,
            patient_name=patient_name,
        )
        return {"ok": True, "saved": form.model_dump(), "still_missing": form.missing()}

    return [save_booking_details]