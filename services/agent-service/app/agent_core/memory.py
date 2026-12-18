MAX_TURNS = 6  # keep the last 6 customer messages and 6 replies

_history_by_phone: dict[str, list[tuple[str, str]]] = {}


def get_history(phone: str) -> list[tuple[str, str]]:
    return list(_history_by_phone.get(phone, []))


def add_turn(phone: str, user_text: str, reply_text: str) -> None:
    history = _history_by_phone.setdefault(phone, [])
    history.append(("user", user_text))
    history.append(("model", reply_text))
    del history[:-MAX_TURNS * 2]