from pydantic import BaseModel, ValidationError, field_validator


WEEKDAYS = {
    "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday",
}
SLOTS = {
        "saturday": ["5:30 PM", "6:15 PM"],
        "monday": ["10:00 AM", "11:30 AM"],
}

BOOKINGS = []

class AvailabilityArgs(BaseModel):
    day:str
    service:str
    @field_validator("day")
    @classmethod
    def day_must_be_weekday(cls,value:str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in WEEKDAYS:
            raise ValueError("Day must be a valid weekday name (e.g., 'Monday').")
        return cleaned 

    @field_validator("service")
    @classmethod
    def service_must_not_be_empty(cls,value:str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Service must not be empty.")
        return cleaned 
    
def check_availability(day: str, service: str) -> dict:
    """Check which appointment slots are free on a given day for a clinic service.

    Use this when the customer asks if a day or time is available.
    Do not use it to book an appointment.

    Args:
        day: Day of the week, like 'Saturday'.
        service: Clinic service, like 'root canal consultation'.
    """
    try:
        args = AvailabilityArgs(day=day,service=service)
    except ValidationError:
        return{
            "ok":False,
            "error_code":"INVALID_ARGUMENTS",
            "hint":"Ask the customer for a weekday like 'Saturday' and a clinic service.",
        }

    return {
        "ok": True,
        "day": args.day,
        "service": args.service,
        "free_slots": SLOTS.get(args.day, []),
    }

class BookingArgs(AvailabilityArgs):
    time: str
    patient_name: str

    @field_validator("time", "patient_name")
    @classmethod
    def must_not_be_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be empty")
        return cleaned

def book_appointment(day: str, time: str, service: str, patient_name: str) -> dict:
    """Book one appointment slot for a patient.

    Use this ONLY after the customer has chosen a specific free slot
    and has clearly said yes to booking it.
    Do not use it to look up slots; use check_availability for that.

    Args:
        day: Day of the week, like 'Saturday'.
        time: The exact slot time, like '6:15 PM'. Must be a free slot.
        service: Clinic service, like 'root canal consultation'.
        patient_name: The patient's name.
    """
    try:
        args = BookingArgs(day=day, time=time, service=service, patient_name=patient_name)
    except ValidationError:
        return {
            "ok": False,
            "error_code": "INVALID_ARGUMENTS",
            "hint": "Ask the customer for the day, time, service and their name.",
        }

    chosen_time = args.time.upper()

    if chosen_time not in SLOTS.get(args.day, []):
        return {
            "ok": False,
            "error_code": "SLOT_NOT_AVAILABLE",
            "hint": "Use check_availability and offer the customer one of the free slots.",
        }

    if any(b["day"] == args.day and b["time"] == chosen_time for b in BOOKINGS):
        return {
            "ok": False,
            "error_code": "SLOT_TAKEN",
            "hint": "That slot was just booked. Offer the customer another free slot.",
        }

    booking = {
        "day": args.day,
        "time": chosen_time,
        "service": args.service,
        "patient_name": args.patient_name,
    }
    BOOKINGS.append(booking)
    return {"ok": True, "booking": booking}

def get_services_and_prices() -> dict:
    """List the services the clinic offers and what each one costs in rupees.

    Use this when the customer asks what services the clinic offers
    or how much a service costs.
    Do not use it to check appointment slots.
    """
    return {
        "services": {
            "cleaning": 800,
            "root canal consultation": 500,
        }
    }

class CancelArgs(BookingArgs):
    service: str = ""

def cancel_appointment(day: str, time: str, patient_name: str) -> dict:

    """Cancel an existing appointment.

    Use this ONLY if the customer wants to cancel an appointment they have already booked.
    Do not use it to look up slots; use check_availability for that.
    DO NOT use it to book an appointment; use book_appointment for that.

    Args:
        day: Day of the week, like 'Saturday'.
        time: The exact time of the booked slot, like '6:15 PM'.
        patient_name: The patient's name.
    """

    try:
        args = CancelArgs(day=day, time=time, patient_name=patient_name)
    except ValidationError:
        return {
            "ok": False,
            "error_code": "INVALID_ARGUMENTS",
            "hint": "Ask the customer for the day, time and their name.",
        }
    
    booking_to_cancel = next(
        (b for b in BOOKINGS if b["day"] == args.day and b["time"] == args.time and b["patient_name"].lower() == args.patient_name.lower()),
        None
    )

    if not booking_to_cancel:
        return {
            "ok": False,
            "error_code": "BOOKING_NOT_FOUND",
            "hint": "The specified booking was not found.",
        }

    BOOKINGS.remove(booking_to_cancel)

    return {
        "ok": True,
        "cancelled": booking_to_cancel
    }

LEADS = []

BUSINESS_INFO = {
    "name": "Javid's Dental Clinic",
    "address":"123 Main Street,Springfield",
    "opening_hours":"Mon-Fri 9am-6pm",
    "phone":"+1-555-123-4567",
}

def get_business_info() -> dict:

    """ Get the clinic's business information 

    Use it when the customer asks for the clinic location,opening hours,or contact information.
    Do not use it to provide prices or free slots.
    """
    return {"ok":True,"business":BUSINESS_INFO}

class LeadArgs(BaseModel):

    name:str
    phone:str
    interest:str

    @field_validator("name", "interest")
    @classmethod
    def must_not_be_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be empty")
        return cleaned
    
    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.isdigit() or len(cleaned) != 10:
            raise ValueError("must be a 10-digit phone number")
        return cleaned

def create_lead(name: str, phone: str, interest: str) -> dict:
    """Create a new lead for the clinic.
    
    Use this when the customer expresses interest in a service and provides their contact  information.
    Dont Use it to book an appointment or check availability.
    
    Args:
        name: the customer's name.
        phone: the customer 10 digit phone number.
        interest: the service the customer is interested in."""
    try:
        args = LeadArgs(name=name,phone=phone,interest=interest)
    except ValidationError:
        return {
            "ok":False,
            "error_code":"INVALID_ARGUMENTS",
            "hint":"Ask the customer for their name, a 10-digit phone number and their interest."
        }
    lead = next((l for l in LEADS if l["phone"] == args.phone),None)
    if lead:
        return {
            "ok":True,
            "already_exists":True,
            "lead":lead
        }
    lead = {
        "name":args.name,
        "phone":args.phone,
        "interest":args.interest
    }
    
    LEADS.append(lead)

    return {
        "ok":True,
        "already_exists":False,
        "lead":lead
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