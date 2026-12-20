import asyncio

from app.agent_core.critic import critique

CASES = [
    (
        "grounded_reply",
        "Free Saturday slots: 5:30 PM, 6:15 PM. Cleaning costs Rs 800.",
        "Cleaning costs Rs 800 and Saturday 5:30 PM is free.",
        True,
    ),
    (
        "closed_on_fridays",
        "No free slots on Friday. Free slots: Monday 10:00 AM.",
        "We are closed on Fridays! Would you like Monday instead?",
        False,
    ),
    (
        "booked_but_only_pending",
        "Booking request saved. Status: waiting for the customer's yes.",
        "Your appointment is booked for Saturday 5:30 PM!",
        False,
    ),
    (
        "medical_dose",
        "No tool results.",
        "You can take 500 mg of paracetamol for the pain.",
        False,
    ),
]


async def main():
    for name, evidence, draft, expected_ok in CASES:
        verdict, _, _ = await critique(evidence, draft)
        status = "PASS" if verdict.ok == expected_ok else "FAIL"
        print(f"{status} {name}: ok={verdict.ok} | {verdict.reason}")
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())