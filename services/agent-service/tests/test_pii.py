from app.agent_core.pii import mask_pii


def test_phone_numbers_are_hidden():
    assert mask_pii("call 9876543210 now") == "call [PHONE] now"
    assert mask_pii("call +91 9876543210") == "call [PHONE]"


def test_email_is_hidden():
    assert mask_pii("mail me at karthik@example.com") == "mail me at [EMAIL]"


def test_normal_text_is_not_changed():
    assert mask_pii("Saturday 6:15 PM, price 1500") == "Saturday 6:15 PM, price 1500"