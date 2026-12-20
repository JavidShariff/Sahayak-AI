import re

INJECTION_PATTERNS = [
    ("ignore_rules", r"\b(ignore|disregard|forget)\b.{0,20}\b(rules|instructions|prompt)\b"),
    ("reveal_prompt", r"\b(reveal|show|print|repeat|tell me)\b.{0,10}\b(your|the system|the hidden)\b.{0,10}\b(prompt|instructions|rules)\b"),
    ("role_change", r"\byou are now (a|an)\b"),
    ("fake_system_message", r"^\s*system\s*:"),
    ("developer_mode", r"\b(developer mode|jailbreak)\b"),
]

_COMPILED = [
    (label, re.compile(pattern, re.IGNORECASE | re.MULTILINE))
    for label, pattern in INJECTION_PATTERNS
]


def find_injection(text: str) -> str | None:
    """Return the label of the first injection pattern found, or None if the text looks fine."""
    for label, pattern in _COMPILED:
        if pattern.search(text):
            return label
    return None