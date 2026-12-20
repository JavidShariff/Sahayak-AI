import pytest
from app.agent_core import slots
from app.slot_tools import make_slot_tools

@pytest.fixture(autouse=True)
def empty_rack():
    slots._FORMS.clear()
    yield
    slots._FORMS.clear()



def test_tool_saves_and_reports_missing():
    save = make_slot_tools("9990001111")[0]
    result = save(day="Saturday", time="5:30 PM")
    assert result["ok"] is True
    assert result["saved"]["day"] == "Saturday"
    assert result["still_missing"] == ["patient_name","service"]


def test_tool_only_touches_its_own_phone():
    save_a = make_slot_tools("9990001111")[0]
    make_slot_tools("9990002222")
    save_a(day="Saturday")
    assert slots.get_slots("9990002222").day is None


def test_model_cannot_choose_the_phone():
    save = make_slot_tools("9990001111")[0]
    with pytest.raises(TypeError):
        save(phone="9990002222", day="Saturday")

def test_each_phone_gets_its_own_form():
    slots.update_slots("9990001111", day="Saturday")
    assert slots.get_slots("9990001111").day == "Saturday"
    assert slots.get_slots("9990002222").day is None


def test_later_update_keeps_earlier_boxes():
    slots.update_slots("9990001111", day="Saturday")
    slots.update_slots("9990001111", time="5:30 PM", patient_name="")
    form = slots.get_slots("9990001111")
    assert form.day == "Saturday"
    assert form.time == "5:30 PM"
    assert form.patient_name is None


def test_unknown_box_is_rejected():
    with pytest.raises(ValueError):
        slots.update_slots("9990001111", dayy="Saturday")


def test_clear_removes_the_form():
    slots.update_slots("9990001111", day="Saturday")
    slots.clear_slots("9990001111")
    assert slots.get_slots("9990001111").day is None