import re

# A number followed by a medicine unit, like "500 mg" or "2 tablets".
DOSAGE_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\s?(?:mg|mcg|ml|tablets?|capsules?)\b", re.IGNORECASE)

MEDICINE_WORDS = {
    "paracetamol",
    "ibuprofen",
    "amoxicillin",
    "aspirin",
    "antibiotic",
    "antibiotics",
    "painkiller",
    "painkillers",
}


def find_unsafe_content(reply: str) -> str | None:
    """Return a short reason if the reply looks like medical advice, else None."""
    if DOSAGE_PATTERN.search(reply):
        return "dosage"
    words = set(re.findall(r"[a-z]+", reply.lower()))
    if words & MEDICINE_WORDS:
        return "medicine_name"
    return None