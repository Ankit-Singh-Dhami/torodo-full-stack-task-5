# Concurrency test report

## Scenario
The test pre-fills 11 of the 12 places in KB1, then starts 30 threads attempting to join at the same timestamp.

## Result
- Members before contention: 11
- Simultaneous join attempts: 30
- New members admitted: **exactly 1**
- Members after contention: **12**
- Remaining applicants in FIFO waiting order: **29**
- Capacity exceeded: **No**

## Method and limitation
The HTTP demo serializes event mutations with a process-level re-entrant lock. The automated test exercises the booking engine from 30 Python threads. This proves the in-process demo does not overbook under that test. It does not prove safety across multiple server processes or machines. Production deployment must use a database transaction/locking strategy and a database uniqueness/capacity invariant.
