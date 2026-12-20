from pydantic import BaseModel, ValidationError, field_validator
import sqlite3
from app.slot_tools import make_slot_tools
from app.agent_core.slots import clear_slots, update_slots
from app import db

PENDING_BOOKINGS = {}  # phone -> the booking waiting for the customer's "yes"

WEEKDAYS = {
    "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday",
}

def _get_booked_times(day: str) -> set:
    connection = db.get_connection()
    try:
        rows = connection.execute(
            "SELECT time FROM bookings WHERE day = ?",
            (day,),
        ).fetchall()
    finally:
        connection.close()
    return {row[0] for row in rows}

SLOTS = {
        "saturday": ["5:30 PM", "6:15 PM"],
        "monday": ["10:00 AM", "11:30 AM"],
}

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

    booked = _get_booked_times(args.day)
    free_slots = [slot for slot in SLOTS.get(args.day, []) if slot not in booked]

    return {
        "ok": True,
        "day": args.day,
        "service": args.service,
        "free_slots": free_slots,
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

    connection = db.get_connection()
    try:
        connection.execute(
            "INSERT INTO bookings (day, time, service, patient_name) VALUES (?, ?, ?, ?)",
            (args.day, chosen_time, args.service, args.patient_name),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        return {
            "ok": False,
            "error_code": "SLOT_TAKEN",
            "hint": "That slot was just booked. Offer the customer another free slot.",
        }
    finally:
        connection.close()

    booking = {
        "day": args.day,
        "time": chosen_time,
        "service": args.service,
        "patient_name": args.patient_name,
    }
    return {"ok": True, "booking": booking}

def request_booking(phone: str, day: str, time: str, service: str, patient_name: str) -> dict:
    """Ask for a booking, but do NOT save it yet. Wait for the customer's yes."""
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

    connection = db.get_connection()
    try:
        already_booked = connection.execute(
            "SELECT 1 FROM bookings WHERE day = ? AND time = ?",
            (args.day, chosen_time),
        ).fetchone()
    finally:
        connection.close()

    if already_booked:
        return {
            "ok": False,
            "error_code": "SLOT_TAKEN",
            "hint": "That slot is already booked. Offer the customer another free slot.",
        }

    PENDING_BOOKINGS[phone] = {
        "day": args.day,
        "time": chosen_time,
        "service": args.service,
        "patient_name": args.patient_name,
    }
    return {
        "ok": True,
        "status": "waiting_for_customer_yes",
        "details": PENDING_BOOKINGS[phone],
        "hint": "Repeat these details to the customer and ask them to reply yes to confirm.",
    }

def confirm_pending_booking(phone: str) -> dict:
    """Called by OUR app after the customer says yes. Never given to the model."""
    note = PENDING_BOOKINGS.get(phone)

    if note is None:
        return {
            "ok": False,
            "error_code": "NOTHING_TO_CONFIRM",
            "hint": "There is no waiting booking. Ask the customer what they want to book.",
        }

    result = book_appointment(
        day=note["day"],
        time=note["time"],
        service=note["service"],
        patient_name=note["patient_name"],
    )

    if result["ok"] or result["error_code"] == "SLOT_TAKEN":
        PENDING_BOOKINGS.pop(phone, None)
        clear_slots(phone)

    return result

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

    chosen_time = args.time.upper()

    connection = db.get_connection()
    try:
        cursor = connection.execute(
            "DELETE FROM bookings WHERE day = ? AND time = ? AND lower(patient_name) = lower(?)",
            (args.day, chosen_time, args.patient_name),
        )
        connection.commit()
        deleted = cursor.rowcount
    finally:
        connection.close()

    if deleted == 0:
        return {
            "ok": False,
            "error_code": "BOOKING_NOT_FOUND",
            "hint": "The specified booking was not found.",
        }

    return {
        "ok": True,
        "cancelled": {
            "day": args.day,
            "time": chosen_time,
            "patient_name": args.patient_name,
        },
    }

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
    connection = db.get_connection()
    try:
        connection.execute(
            "INSERT INTO leads (name, phone, interest) VALUES (?, ?, ?)",
            (args.name, args.phone, args.interest),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        row = connection.execute(
            "SELECT name, phone, interest FROM leads WHERE phone = ?",
            (args.phone,),
        ).fetchone()
        return {
            "ok": True,
            "already_exists": True,
            "lead": {"name": row[0], "phone": row[1], "interest": row[2]},
        }
    finally:
        connection.close()

    return {
        "ok": True,
        "already_exists": False,
        "lead": {"name": args.name, "phone": args.phone, "interest": args.interest},
    }

def make_customer_tools(customer_phone: str) -> list:
    def save_lead(name: str, interest: str) -> dict:
        """Save a lead for the customer who is chatting right now.

        Use this when the customer shows interest in a service and gives their name.
        Do not use it to book an appointment or check free slots.
        Do not ask the customer for a phone number; it is added automatically.

        Args:
            name: the customer's name.
            interest: the service the customer is interested in.
        """
        return create_lead(name=name, phone=customer_phone, interest=interest)

    def request_appointment(
        day: str = "",
        time: str = "",
        service: str = "",
        patient_name: str = "",
    ) -> dict:
        """Ask to book a slot for the customer who is chatting right now.

        Use this after the customer has chosen a specific free slot and given their name.
        Pass only what the customer actually said; leave the rest empty. Details saved
        earlier in this chat are used automatically. If something is missing, the result
        tells you what to ask the customer; never guess it.
        This does NOT book anything yet. After it succeeds, repeat the day, time,
        service and name to the customer and ask them to reply yes to confirm.
        Do not use it to look up slots; use check_availability for that.
        Do not ask for a phone number; it is added automatically.

        Args:
            day: Day of the week, like 'Saturday'.
            time: The exact slot time, like '6:15 PM'. Must be a free slot.
            service: Clinic service, like 'root canal consultation'.
            patient_name: The patient's name.
        """
        form = update_slots(
            customer_phone,
            day=day,
            time=time,
            service=service,
            patient_name=patient_name,
        )
        if not form.is_complete():
            return {
                "ok": False,
                "error_code": "MISSING_DETAILS",
                "hint": "Ask the customer for: " + ", ".join(form.missing()) + ".",
            }
        return request_booking(
            phone=customer_phone,
            day=form.day,
            time=form.time,
            service=form.service,
            patient_name=form.patient_name,
        )

    return [save_lead, request_appointment,*make_slot_tools(customer_phone)]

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

READ_TOOLS = [check_availability, get_services_and_prices, get_business_info]
WRITE_TOOLS = [book_appointment, cancel_appointment, create_lead]