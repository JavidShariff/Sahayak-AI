from app.agent_core.output_filter import find_unsafe_content


def test_dosage_is_blocked():
    assert find_unsafe_content("Take 500 mg twice a day") == "dosage"


def test_medicine_name_is_blocked():
    assert find_unsafe_content("You can try Paracetamol for the pain") == "medicine_name"


def test_normal_clinic_reply_is_allowed():
    assert find_unsafe_content("Saturday 6:15 PM is free. Shall I book it?") is None