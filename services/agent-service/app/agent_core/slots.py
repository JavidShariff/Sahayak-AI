from pydantic import BaseModel

class BookingSlots(BaseModel):
    patient_name: str | None = None
    service: str | None = None
    day: str | None = None
    time: str | None = None

    def missing(self) -> list[str]:
        """Names of the boxes that are still empty."""
        return [name for name, value in self.model_dump().items() if not value]

    def is_complete(self) -> bool:
        return not self.missing()

_FORMS: dict[str, BookingSlots] = {}


def get_slots(phone: str) -> BookingSlots:
    """Give back this phone's form. Make a new empty one the first time."""
    if phone not in _FORMS:
        _FORMS[phone] = BookingSlots()
    return _FORMS[phone]


def update_slots(phone: str, **fields) -> BookingSlots:
    """Fill boxes on this phone's form. Empty values are ignored."""
    form = get_slots(phone)
    for name, value in fields.items():
        if name not in BookingSlots.model_fields:
            raise ValueError(f"Unknown booking box: {name}")
        if value:
            setattr(form, name, value)
    return form


def clear_slots(phone: str) -> None:
    """Throw this phone's form away (after booking or cancelling)."""
    _FORMS.pop(phone, None)