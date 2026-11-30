from app.tools import book_appointment, check_availability, cancel_appointment, create_lead,get_business_info
from app import tools

def test_valid_request_returns_slots():
    result = check_availability("Saturday", "cleaning")
    assert result["ok"] is True
    assert "5:30 PM" in result["free_slots"]


def test_bad_day_returns_structured_error():
    result = check_availability("Funday", "cleaning")
    assert result["ok"] is False
    assert result["error_code"] == "INVALID_ARGUMENTS"

def test_day_with_spaces_still_finds_slots():
    result = check_availability("  Saturday ", "cleaning")
    assert result["free_slots"] == ["5:30 PM", "6:15 PM"]

def test_booking_works_then_blocks_double_booking(monkeypatch):
    monkeypatch.setattr(tools, "BOOKINGS", [])
    first = book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")
    assert first["ok"] is True
    second = book_appointment("Saturday", "6:15 pm", "cleaning", "Priya")
    assert second["error_code"] == "SLOT_TAKEN"


def test_booking_rejects_a_slot_that_is_not_free(monkeypatch):
    monkeypatch.setattr(tools, "BOOKINGS", [])
    result = book_appointment("Saturday", "9:00 AM", "cleaning", "Karthik")
    assert result["error_code"] == "SLOT_NOT_AVAILABLE"

def test_cancel_frees_the_slot(monkeypatch):
    monkeypatch.setattr(tools, "BOOKINGS", [])
    book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")
    cancelled = cancel_appointment("Saturday", "6:15 PM", "Karthik")
    assert cancelled["ok"] is True
    again = book_appointment("Saturday", "6:15 PM", "cleaning", "Priya")
    assert again["ok"] is True

def test_cancel_nonexistent_booking_returns_error(monkeypatch):
    monkeypatch.setattr(tools,"BOOKINGS",[])
    cancelled = cancel_appointment("Saturday","6:15 PM","Kartick")
    assert cancelled["ok"] is False
    assert cancelled["error_code"] == "BOOKING_NOT_FOUND"

def test_cancel_wrong_patient_name_returns_error(monkeypatch):
    monkeypatch.setattr(tools,"BOOKINGS",[])
    book_appointment("Saturday","6:15 PM","cleaning","Karthik")
    cancelled = cancel_appointment("Saturday","6:15 PM","Priya")
    assert cancelled["ok"] is False
    assert cancelled["error_code"] == "BOOKING_NOT_FOUND"

def test_create_lead_once(monkeypatch):
    monkeypatch.setattr(tools,"LEADS",[])
    result = create_lead("Karthik","1234567890","dental cleaning")
    assert result["ok"] is True
    assert result["already_exists"] is False
    second_result = create_lead("Karthik","1234567890","dental cleaning")
    assert second_result["ok"] is True
    assert second_result["already_exists"] is True

def test_create_lead_with_wrong_phone_number(monkeypatch):
    monkeypatch.setattr(tools,"LEADS",[])
    result = create_lead("Karthik","12345","dental cleaning")
    assert result["ok"] is False
    assert result["error_code"] == "INVALID_ARGUMENTS"

def test_business_info():
    result = get_business_info()
    assert result["ok"] == True
