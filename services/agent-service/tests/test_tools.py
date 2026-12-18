import asyncio
from pydantic import BaseModel, Field
import inspect
from fastapi.testclient import TestClient
from app import main
import pytest
from app import db
from app.tool_runner import run_tool_calls
from app.tools import (
    READ_TOOLS,
    WRITE_TOOLS,
    book_appointment,
    cancel_appointment,
    check_availability,
    create_lead,
    get_business_info,
    get_services_and_prices,
    make_customer_tools,
    PENDING_BOOKINGS,
    request_booking,
    confirm_pending_booking
)

# @pytest.fixture marks a helper that pytest runs around your tests.
# autouse=True means every test in this file uses it automatically, so you don't have to remember to call it.
# The code before yield runs before each test, and the code after yield runs after it. Both empty the board.

@pytest.fixture(autouse=True)
def empty_pending_board():
    PENDING_BOOKINGS.clear()
    yield
    PENDING_BOOKINGS.clear()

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

def test_booking_works_then_blocks_double_booking():
    first = book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")
    assert first["ok"] is True
    second = book_appointment("Saturday", "6:15 pm", "cleaning", "Priya")
    assert second["error_code"] == "SLOT_TAKEN"

def test_booking_rejects_a_slot_that_is_not_free():
    result = book_appointment("Saturday", "9:00 AM", "cleaning", "Karthik")
    assert result["error_code"] == "SLOT_NOT_AVAILABLE"

def test_cancel_frees_the_slot():
    book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")
    cancelled = cancel_appointment("Saturday", "6:15 PM", "Karthik")
    assert cancelled["ok"] is True
    again = book_appointment("Saturday", "6:15 PM", "cleaning", "Priya")
    assert again["ok"] is True

def test_cancel_nonexistent_booking_returns_error():
    cancelled = cancel_appointment("Saturday","6:15 PM","Kartick")
    assert cancelled["ok"] is False
    assert cancelled["error_code"] == "BOOKING_NOT_FOUND"

def test_cancel_wrong_patient_name_returns_error():
    book_appointment("Saturday","6:15 PM","cleaning","Karthik")
    cancelled = cancel_appointment("Saturday","6:15 PM","Priya")
    assert cancelled["ok"] is False
    assert cancelled["error_code"] == "BOOKING_NOT_FOUND"

def test_create_lead_once():
    print("database file:", db.DB_PATH)
    result = create_lead("Karthik", "1234567890", "dental cleaning")
    assert result["ok"] is True
    assert result["already_exists"] is False
    second_result = create_lead("Karthik", "1234567890", "dental cleaning")
    assert second_result["ok"] is True
    assert second_result["already_exists"] is True

    connection = db.get_connection()
    count = connection.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    connection.close()
    assert count == 1

def test_create_lead_with_wrong_phone_number():
    result = create_lead("Karthik","12345","dental cleaning")
    assert result["ok"] is False
    assert result["error_code"] == "INVALID_ARGUMENTS"

def test_business_info():
    result = get_business_info()
    assert result["ok"] == True

def test_read_tools_do_not_leak_patient_data():
    book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")
    create_lead("Priya", "9840012345", "whitening")

    results = [
        check_availability("Saturday", "cleaning"),
        get_services_and_prices(),
        get_business_info(),
    ]
    text = str(results)

    assert "Karthik" not in text
    assert "Priya" not in text
    assert "9840012345" not in text

def test_booked_slot_is_not_listed_as_free():
    before = check_availability("Saturday", "cleaning")
    assert "6:15 PM" in before["free_slots"]

    book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")

    after = check_availability("Saturday", "cleaning")
    assert "6:15 PM" not in after["free_slots"]
    assert "5:30 PM" in after["free_slots"]

def test_read_tools_are_the_expected_ones():
    names = {tool.__name__ for tool in READ_TOOLS}
    assert names == {"check_availability", "get_services_and_prices", "get_business_info"}

def test_no_tool_is_both_read_and_write():
    assert set(READ_TOOLS) & set(WRITE_TOOLS) == set()

def test_booking_is_saved_in_the_database():

    book_appointment("Saturday", "6:15 PM", "cleaning", "Karthik")

    connection = db.get_connection()
    rows = connection.execute(
        "SELECT day, time, patient_name FROM bookings"
    ).fetchall()
    connection.close()

    assert rows == [("saturday", "6:15 PM", "Karthik")]

class FakeCall:
    def __init__(self, name, args):
        self.name = name
        self.args = args

def test_cheat_attempt_through_the_tool_runner_saves_nothing():

    tools = make_customer_tools("9840012345")
    tool_by_name = {tool.__name__: tool for tool in tools}
    calls = [
        FakeCall("save_lead", {"name": "Karthik", "interest": "whitening", "phone": "1111111111"})
    ]

    results = asyncio.run(run_tool_calls(calls, tool_by_name))

    assert results[0]["error_code"] == "TOOL_FAILED"

    connection = db.get_connection()
    count = connection.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    connection.close()
    assert count == 0

def test_no_customer_facing_tool_accepts_a_phone_or_tenant_input():

    customer_tools = READ_TOOLS + make_customer_tools("9840012345")
    for tool in customer_tools:
        names = inspect.signature(tool).parameters
        assert "phone" not in names
        assert "tenant_id" not in names

def test_customer_tool_hides_the_phone_input():
    customer_tools = make_customer_tools("9840012345")
    names = inspect.signature(customer_tools[0]).parameters
    assert "phone" not in names

def test_customer_tool_saves_the_server_phone():
    customer_tools = make_customer_tools("9840012345")
    customer_tools[0]("Karthik", "whitening")

    connection = db.get_connection()
    rows = connection.execute("SELECT phone FROM leads").fetchall()
    connection.close()

    assert rows == [("9840012345",)]

def test_model_cannot_override_the_phone():
    customer_tools = make_customer_tools("9840012345")
    with pytest.raises(TypeError):
        customer_tools[0]("Karthik", "whitening", phone="1111111111")

def test_request_booking_invalid_arguments():
    result = request_booking("+911", "", "", "", "")
    assert result["error_code"] == "INVALID_ARGUMENTS"

def test_request_booking_unknown_slot():
    result = request_booking("+911", "Saturday", "3:33 AM", "cleaning", "Karthik")
    assert result["error_code"] == "SLOT_NOT_AVAILABLE"

def test_request_booking_saves_note_not_booking():
    PENDING_BOOKINGS.clear()
    result = request_booking("+911", "Saturday", "6:15 PM", "root canal consultation", "Karthik")
    assert result["ok"] is True
    assert "+911" in PENDING_BOOKINGS

def test_confirm_with_no_note():
    result = confirm_pending_booking("+911")
    assert result["error_code"] == "NOTHING_TO_CONFIRM"

def test_confirm_makes_real_booking_and_clears_note():
    request_booking("+911", "Saturday", "6:15 PM", "root canal consultation", "Karthik")
    result = confirm_pending_booking("+911")
    assert result["ok"] is True
    assert "+911" not in PENDING_BOOKINGS

def test_two_customers_same_slot_only_one_wins():

    request_booking("+911", "Saturday", "6:15 PM", "root canal consultation", "Karthik")
    request_booking("+922", "Saturday", "6:15 PM", "root canal consultation", "Meena")
    first = confirm_pending_booking("+911")
    second = confirm_pending_booking("+922")
    assert first["ok"] is True
    assert second["error_code"] == "SLOT_TAKEN"

def test_request_appointment_hides_phone_input():
    request_appointment = make_customer_tools("+911")[1]
    parameters = inspect.signature(request_appointment).parameters
    assert "phone" not in parameters

def test_request_appointment_uses_server_phone():
    request_appointment = make_customer_tools("+911")[1]
    result = request_appointment("Saturday", "6:15 PM", "root canal consultation", "Karthik")
    assert result["ok"] is True
    assert "+911" in PENDING_BOOKINGS

def test_yes_confirms_waiting_booking():
    request_booking("9876543210", "Saturday", "6:15 PM", "root canal consultation", "Karthik")
    with TestClient(main.app) as client:
        response = client.post("/chat", json={"message": "YES", "phone": "9876543210"})
    assert response.status_code == 200
    assert "Booked" in response.json()["reply"]

def test_yes_without_waiting_booking_goes_to_gemini(monkeypatch):
    async def fake_ask(message, tools=None, history=None):
        return "gemini reply"

    monkeypatch.setattr(main, "ask_gemini_async", fake_ask)
    with TestClient(main.app) as client:
        response = client.post("/chat", json={"message": "yes", "phone": "9876543210"})
    assert response.json()["reply"] == "gemini reply"

def test_chat_gives_gemini_the_customer_tools(monkeypatch):
    seen = {}

    async def fake_ask(message, tools=None, history=None):
        seen["names"] = [tool.__name__ for tool in tools]
        return "ok"

    monkeypatch.setattr(main, "ask_gemini_async", fake_ask)
    with TestClient(main.app) as client:
        client.post("/chat", json={"message": "hi", "phone": "9876543210"})
    assert "request_appointment" in seen["names"]
    assert "confirm_pending_booking" not in seen["names"]