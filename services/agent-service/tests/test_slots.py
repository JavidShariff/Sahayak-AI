from app.agent_core.slots import BookingSlots
from app.agent_core import slots
def test_new_form_is_always_empty():
    slots = BookingSlots()
    assert slots.missing() == ["patient_name","service", "day", "time"]
    assert slots.is_complete() is False

def test_filled_box_leaves_the_missing_list():
    slots = BookingSlots(patient_name = "John Doe")
    assert slots.missing() == ["service", "day", "time"]
    assert slots.is_complete() is False

def test_complete_form():
    slots = BookingSlots(
        service="consultation", day="Saturday", time="5:30 PM", patient_name="Karthik"
    )
    assert slots.missing() == []
    assert slots.is_complete() is True

def test_customer_tools_include_the_form_tool():
    from app.tools import make_customer_tools

    names = [tool.__name__ for tool in make_customer_tools("9990001111")]
    assert names == ["save_lead", "request_appointment", "save_booking_details"]

def test_appointment_asks_for_missing_details(monkeypatch):
    from app import tools

    monkeypatch.setattr(tools, "request_booking", lambda **kw: {"ok": True, "args": kw})
    request = tools.make_customer_tools("9990001111")[1]
    result = request(day="Saturday", time="5:30 PM")
    assert result["ok"] is False
    assert result["error_code"] == "MISSING_DETAILS"
    assert "service" in result["hint"]
    assert "patient_name" in result["hint"]


def test_appointment_uses_details_saved_earlier(monkeypatch):
    from app import tools

    monkeypatch.setattr(tools, "request_booking", lambda **kw: {"ok": True, "args": kw})
    request = tools.make_customer_tools("9990001111")[1]
    save = tools.make_customer_tools("9990001111")[2]
    save(service="root canal consultation", patient_name="Karthik")
    result = request(day="Saturday", time="5:30 PM")
    assert result["ok"] is True
    assert result["args"]["patient_name"] == "Karthik"

def test_confirming_clears_the_form(monkeypatch):
    from app import tools

    monkeypatch.setattr(tools, "book_appointment", lambda **kw: {"ok": True})
    phone = "9990001111"
    details = {"day": "Saturday", "time": "5:30 PM", "service": "cleaning", "patient_name": "Karthik"}
    slots.update_slots(phone, **details)
    tools.PENDING_BOOKINGS[phone] = dict(details)

    tools.confirm_pending_booking(phone)

    assert slots.get_slots(phone).day is None
    assert phone not in tools.PENDING_BOOKINGS


def test_saying_no_clears_the_form():
    from fastapi.testclient import TestClient

    from app import tools
    from app.main import app

    phone = "9990001111"
    details = {"day": "Saturday", "time": "5:30 PM", "service": "cleaning", "patient_name": "Karthik"}
    slots.update_slots(phone, **details)
    tools.PENDING_BOOKINGS[phone] = dict(details)

    response = TestClient(app).post("/chat", json={"phone": phone, "message": "no"})

    assert response.status_code == 200
    assert slots.get_slots(phone).day is None