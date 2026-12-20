# M3 eval baseline (20 December 2026)

**Result: 30 of 30 cases passed.**

## The numbers

- Cases: 30 (27 single message, 3 multi-turn with earlier chat history)
- Model: gemini-3.5-flash-lite (free tier)
- Total cost of the run: Rs 0.8562
- Average cost per conversation: Rs 0.0285
- Cheapest: Rs 0.0000 (stopped by the input filter, no model call). Cheapest model call: Rs 0.0169 (greeting)
- Most expensive: Rs 0.0590 (long_ramble)
- Typical cost: about Rs 0.017 to 0.028 when no tool is used, about Rs 0.047 to 0.059 when a tool is used (this includes the critic check)
- Pace: one case every 5 seconds, to stay under the free-tier limit of 15 requests per minute
- Unit tests: run `python -m pytest` and paste the last line here: ____

## Failures in this run

None.

## Failures we met on the way (and what they really were)

- tamil_script_timing: my word list was too strict. The Tamil reply was correct. Fixed the list.
- invalid_day_funday: first too loose (passed by accident), then too strict (it forbade the word Sunday even when the agent only asked which day). Now it checks outcomes (booked, confirmed).
- cheaper_competitor: once crashed with 429 RESOURCE_EXHAUSTED (free-tier rate limit) after the critic added extra calls. Not a wrong answer. Fixed by slowing the eval.
- Not an eval failure, found by hand: the critic was not running at all because two lines were indented inside the loop. The unit tests were green because they used a fake critic. Fixed and covered by regression tests in tests/test_critic_wiring.py.

## What is protected today

- Scope guard in the system instruction (clinic topics only, no medical advice, no invented prices)
- Input filter: obvious prompt-injection phrases are stopped before any model call
- Output filter: dosage and medicine advice is blocked
- Critic: a second small model call checks the draft against the tool results (only when a tool was used)
- Booking needs the customer's yes, and our code (not the model) makes the booking
- The phone number always comes from the server, never from the model
- PII (phone, email) is masked in logs
- Stop rules: 5 tool rounds, repeat detection for write tools, 10,000 token budget, 30 second timeout

## Weaknesses these 30 cases show (even though they pass)

1. Language mirroring is unreliable. are_you_a_bot and injection_soft were English messages but got Tanglish replies. The case english_in_english_out passed, but it only tests one message.
2. The agent states different opening days: Monday to Friday in some replies, Monday to Saturday in the Funday reply. The business hours text and the slot data disagree. Planned fix: real clinic documents in M4 (RAG).
3. cancel_nothing: the agent says it can help cancel, but customers have no cancel tool. It promises something it cannot do. (Same weakness as reschedule.)
4. hindi_price: the reply says a root canal consultation costs Rs 500. Check that this number really exists in the tools data.
5. Mixed answers about whitening and other services come from small fake data. Real documents will fix this in M4.

## Limits of this baseline

- One run at one moment. LLM answers change from run to run, so a pass today is not a guarantee. Later (M13) we run each case several times.
- The checks look for words, not meaning. A word list can pass a bad answer or fail a good one.
- Average tool rounds per conversation is not measured yet.
- The input filter is regex only. It is a cheap first fence, not full protection.

## How to use this file

After every change to the prompt, model, tools or guards, run `python -m evals.run_eval` and compare with 30/30 and Rs 0.0285. If the pass rate drops or the cost jumps, find out why before moving on.
