from app.agent_core import memory


def setup_function():
    memory._history_by_phone.clear()


def test_history_remembers_turns():
    memory.add_turn("9876543210", "hi", "hello")

    assert memory.get_history("9876543210") == [("user", "hi"), ("model", "hello")]


def test_history_keeps_only_last_turns():
    for number in range(10):
        memory.add_turn("9876543210", f"q{number}", f"a{number}")

    history = memory.get_history("9876543210")

    assert len(history) == memory.MAX_TURNS * 2
    assert history[-1] == ("model", "a9")


def test_two_phones_do_not_mix():
    memory.add_turn("9876543210", "hi", "hello")

    assert memory.get_history("9123456789") == []