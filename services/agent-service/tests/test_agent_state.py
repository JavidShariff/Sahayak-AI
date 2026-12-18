from app.agent_core.state import AgentState


def test_new_state_is_running():
    state = AgentState(goal="Is Saturday evening free?")
    assert state.is_running
    assert state.iteration == 0


def test_next_iteration_counts_up_and_stops_at_limit():
    state = AgentState(goal="x", max_iterations=2)
    assert state.next_iteration() is True
    assert state.next_iteration() is True
    assert state.next_iteration() is False
    assert state.stop_reason == "max_iterations"


def test_token_usage_stops_state_at_budget():
    state = AgentState(goal="x", max_tokens=10)

    assert state.record_token_usage(4) is True
    assert state.tokens_used == 4
    assert state.record_token_usage(6) is False
    assert state.tokens_used == 10
    assert state.stop_reason == "budget_exceeded"
    assert state.next_iteration() is False


def test_stop_sets_reason_and_blocks_more_rounds():
    state = AgentState(goal="x")
    state.stop("final_answer")
    assert not state.is_running
    assert state.next_iteration() is False


def test_same_tool_call_is_detected_even_if_argument_order_changes():
    state = AgentState(goal="Check Saturday availability")

    # These are the same request; only the order of the argument labels changed.
    assert state.record_tool_call(
        "check_availability",
        {"day": "Saturday", "service": "cleaning"},
    )
    assert not state.record_tool_call(
        "check_availability",
        {"service": "cleaning", "day": "Saturday"},
    )

    # A different day is a different request and may be run.
    assert state.record_tool_call(
        "check_availability",
        {"day": "Monday", "service": "cleaning"},
    )
def test_agent_stops_when_time_is_over():
    state = AgentState(goal="hi", max_seconds=0)

    assert state.next_iteration() is False
    assert state.stop_reason == "timeout"

def test_cost_estimate_uses_input_and_output_prices(monkeypatch):
    from app import config
    from app.agent_core.cost import estimate_cost_inr

    monkeypatch.setattr(config, "INPUT_USD_PER_MILLION", 1.0)
    monkeypatch.setattr(config, "OUTPUT_USD_PER_MILLION", 2.0)
    monkeypatch.setattr(config, "USD_TO_INR", 100.0)

    # 1 million in = $1, 1 million out = $2, total $3 = Rs 300
    assert estimate_cost_inr(1_000_000, 1_000_000) == 300.0

def test_repeated_write_call_is_blocked():
    state = AgentState(goal="hi")

    assert state.record_tool_call("save_lead", {"name": "Karthik"}) is True
    assert state.record_tool_call("save_lead", {"name": "Karthik"}) is False


def test_repeated_read_call_is_allowed():
    state = AgentState(goal="hi")

    assert state.record_tool_call("check_availability", {"day": "Sat"}, allow_repeat=True) is True
    assert state.record_tool_call("check_availability", {"day": "Sat"}, allow_repeat=True) is True