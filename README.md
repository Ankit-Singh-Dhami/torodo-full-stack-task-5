# Task 5: Batch Booking with a Fair Waiting List

**Torodo Internship · Full Stack Development · Capstone**

A runnable Python-standard-library booking demo for Khelbaadi Turfs (fictional training data). It includes a parent portal, front-desk overview, JSON API, deterministic event replay, SQL schema, automated tests and replay artifacts.

## Run locally

Requires Python 3.10+; no third-party packages are required.

```bash
python3 app.py
```

Open `http://127.0.0.1:8000` (parent portal) or `http://127.0.0.1:8000/desk` (desk view).

For deterministic API requests, run with the request clock:

```bash
CLOCK=request python3 app.py
```

In request-clock mode, `POST /api/events` uses the event's `at` value. In normal mode it uses server time and ignores the submitted timestamp.

## Verify the work

```bash
python3 -m unittest -v
python3 replay.py
```

`replay.py` replays the supplied practice month and proof month from empty engines, regenerating `practice_results.jsonl`, `practice_compare.txt`, `practice_end_actual.json`, `proof_results.jsonl` and `proof_end.json`.

### Verified practice result

- **420/420** practice event results match the supplied expected results.
- The final members and waiting lists match `practice_month_end.json`.
- All six automated tests pass, including a 30-thread last-place contention test.

The proof month contains no expected result labels. `proof_summary.md` reports the replay output without claiming reviewer parity.

## Features

- Phone normalization uses the final ten digits.
- Duplicate enrolment and overlapping batch times are rejected.
- Waiting lists are FIFO; a released place is offered to the first person waiting.
- Offers expire at exactly 24 hours; accepting at the expiry instant is too late.
- Fee checks occur at 00:00 on the 8th, before offer expiry handling and subsequent offers.
- Payment is recorded once per active membership period and month; a fresh membership after leaving begins a new payment period.
- Append-only in-memory event history and plain-language history messages.
- Parent page for batch availability, joining, checking status, accepting offers and leaving.
- Desk page for batch totals, masked waiting-list phone numbers, offers and person history.
- SQLite schema/migration provided for relational persistence and uniqueness constraints.

## API

- `POST /api/events` — submit one event.
- `GET /api/batches/:id?at=...` — batch members, waiting list, offers and free places.
- `GET /api/people/:phone/history` — plain-language history with masked phone display.

## Project files

- `app.py` — booking rules, HTTP server and API.
- `web/` — responsive parent and desk pages.
- `migrations/001_init.sql` — relational schema with uniqueness and foreign-key constraints.
- `test_booking.py` — six automated rule and concurrency tests.
- `replay.py` — practice/proof replay runner.
- `practice_compare.txt` — event-by-event comparison against the practice answer key.
- `proof_results.jsonl`, `proof_end.json` — proof replay artifacts.
- `desk_guide.pdf` — one-page desk guide.
- `internship_report_task5.md` and `task5_slides.pptx` — report section and presentation draft.

## Important implementation scope

This is a local training/demo implementation. The HTTP demo currently keeps live booking state in memory and uses a process-level lock; it does **not** yet connect the supplied SQLite migration to runtime persistence or provide production authentication for `/desk`. The migration documents the intended relational constraints, but it is not represented as a completed persistent integration. Before public deployment, wire all writes and reads to SQLite/PostgreSQL transactions, enforce capacity and active-membership uniqueness in the database, add desk authentication/authorization, and use a durable scheduler/outbox for time-based jobs and notifications. Do not use real customer data with this demo.

## Data notice

All names, venues, phone numbers and events in the supplied data are synthetic and created for Torodo training.
