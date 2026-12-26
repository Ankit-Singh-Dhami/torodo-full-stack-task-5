# Internship report addendum — Task 5

> Add this project section to the full internship report. Complete the cover-page and internship details from your official records; do not submit placeholders as facts.

## Project: Batch Booking with a Fair Waiting List

### Objective
The task was to design a fair booking workflow for six coaching batches. The system needed to manage limited places, waiting lists, offers, membership payments and a record of events. The supplied company and customer data are fictional training data.

### Work completed
I inspected the batch definitions, booking rules, API contract and two event datasets. I implemented a booking engine with phone-number normalization, duplicate-enrolment checks, schedule-conflict checks, FIFO waiting lists, 24-hour offers, leave handling and monthly fee checks. I created a small HTTP API and responsive parent and desk pages. I also supplied a SQL migration describing the relational tables and uniqueness constraints.

### Verification and result
The practice replay contains 420 events. The implementation matched all 420 supplied expected results, and its final member and waiting-list state matched the supplied practice end-state file. Six automated tests passed, including phone normalization, duplicate/time-clash handling, waiting-list promotion, exact offer expiry, payment handling and a 30-thread contention test. In the contention test, one of 30 simultaneous requests received the final place and the remaining 29 were queued. The proof dataset contains 459 events and was replayed from an empty engine; its outputs are included as generated artifacts. The proof dataset does not include an answer key, so no reviewer-match percentage is claimed.

### Challenges and limitations
The most difficult parts were time-dependent rules and the ordering of fee checks and offer expiries. I used an injectable request clock so that the event files could be replayed deterministically. The 24-hour boundary is tested at the exact expiry instant. The local web demo currently keeps state in memory and uses a process-level lock. Although a SQLite migration is included, runtime persistence and desk authentication are not complete. A production version would need transactional database writes, durable scheduled jobs, authenticated desk access and an outbox for notifications.

### Learning
This project strengthened my understanding of backend business rules, API design, data normalization, SQL constraints, deterministic testing, concurrency and responsive web interfaces. It also showed why edge cases around dates, duplicate actions and simultaneous requests must be tested explicitly.

### Link
GitHub repository: [add your public repository URL after publishing]
