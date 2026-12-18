from app.agent_core.policy import SYSTEM_INSTRUCTION


def test_policy_covers_the_key_safety_rules():
    text = SYSTEM_INSTRUCTION.lower()

    assert "only help with this clinic" in text
    assert "never diagnose" in text
    assert "never invent prices" in text