# Test Cases and Expected Outputs

All expected values below were **calculated by hand** and are checked automatically by
`tests/run_tests.py` (run with `make test`).

Formulas: **TAT = Completion - Arrival**, **WT = TAT - Burst**, **Response = First start - Arrival**,
**CPU utilization = busy time / total time**, **Throughput = processes / total time**.
The timeline starts at t = 0. Priority: **lower number = higher priority**.
Tie-breaking: earlier arrival, then input order.

Workload notation: `PID(arrival, burst, priority)`.

---

## TC1 - Different arrival times

`P1(0,5,2)  P2(1,3,4)  P3(2,8,1)  P4(3,6,3)`

| Algorithm | Gantt chart | Completion (P1,P2,P3,P4) | Avg WT | Avg TAT |
|---|---|---|---|---|
| FCFS | P1 0-5, P2 5-8, P3 8-16, P4 16-22 | 5, 8, 16, 22 | 5.75 | 11.25 |
| SJF | P1 0-5, P2 5-8, P4 8-14, P3 14-22 | 5, 8, 22, 14 | 5.25 | 10.75 |
| Priority | P1 0-5, P3 5-13, P4 13-19, P2 19-22 | 5, 22, 13, 19 | 7.75 | 13.25 |
| Round Robin q=2 | P1 0-2, P2 2-4, P3 4-6, P1 6-8, P4 8-10, P2 10-11, P3 11-13, P1 13-14, P4 14-16, P3 16-18, P4 18-20, P3 20-22 | 14, 11, 22, 20 | 9.75 | 15.25 |

Hand calculation, FCFS: WT = 0, 4, 6, 13 -> 23/4 = 5.75. TAT = 5, 7, 14, 19 -> 45/4 = 11.25.
CPU utilization 100 % (busy 22 of 22), throughput 4/22 = 0.1818.

Hand calculation, SJF: at t=5 the ready set is {P2:3, P3:8, P4:6} -> P2; at t=8 {P3:8, P4:6} -> P4.
TAT = 5, 7, 20, 11 -> 43/4 = 10.75. WT = 0, 4, 12, 5 -> 21/4 = 5.25.

Hand calculation, Priority: at t=5 the ready set is {P2:pri 4, P3:pri 1, P4:pri 3} -> P3, then P4, then P2.
TAT = 5, 21, 11, 16 -> 53/4 = 13.25. WT = 0, 18, 3, 10 -> 31/4 = 7.75.

Hand calculation, Round Robin q=2 (queue after each slice; arrivals are queued before the preempted process):
`[P1] -> P1(0-2) -> [P2,P3,P1] -> P2(2-4) -> [P3,P1,P4,P2] -> P3(4-6) -> [P1,P4,P2,P3] -> P1(6-8) -> ...`
TAT = 14, 10, 20, 17 -> 61/4 = 15.25. WT = 9, 7, 12, 11 -> 39/4 = 9.75. Response = 0, 1, 2, 5.

**Observation:** SJF gives the best average waiting/turnaround time here; Round Robin gives the best
response time (average 2.00) but the worst waiting time. No algorithm wins every metric.

## TC2 - Processes arriving simultaneously

`P1(0,6,3)  P2(0,2,1)  P3(0,4,2)`

| Algorithm | Gantt chart | Completion (P1,P2,P3) | Avg WT | Avg TAT |
|---|---|---|---|---|
| FCFS | P1 0-6, P2 6-8, P3 8-12 | 6, 8, 12 | 4.67 | 8.67 |
| SJF | P2 0-2, P3 2-6, P1 6-12 | 12, 2, 6 | 2.67 | 6.67 |
| Priority | P2 0-2, P3 2-6, P1 6-12 | 12, 2, 6 | 2.67 | 6.67 |
| Round Robin q=3 | P1 0-3, P2 3-5, P3 5-8, P1 8-11, P3 11-12 | 11, 5, 12 | 5.33 | 9.33 |

SJF and Priority coincide because the priorities happen to be in the same order as the burst times.

## TC3 - CPU idle periods

`P1(2,3,1)  P2(10,2,1)  P3(11,1,1)`

All four algorithms (Round Robin with q=2) produce the same schedule:

`IDLE 0-2, P1 2-5, IDLE 5-10, P2 10-12, P3 12-13`

Completion 5, 12, 13. TAT = 3, 2, 2 -> 2.33. WT = 0, 0, 1 -> 0.33.
CPU utilization = 6/13 = **46.15 %**, throughput = 3/13 = **0.2308**.
(In Round Robin P1's slices 2-4 and 4-5 are merged into one block 2-5.)

## TC4 - Equal burst times (and equal priorities)

`P1(0,4,1)  P2(0,4,1)  P3(1,4,1)`

FCFS, SJF and Priority all give `P1 0-4, P2 4-8, P3 8-12` (ties resolved by earlier arrival, then input order).
Completion 4, 8, 12. TAT = 4, 8, 11 -> 7.67. WT = 0, 4, 7 -> 3.67.

## TC5 - Equal priorities

`P1(0,5,2)  P2(0,3,2)  P3(0,1,1)`

| Algorithm | Gantt chart | Completion (P1,P2,P3) | Avg WT | Avg TAT |
|---|---|---|---|---|
| Priority | P3 0-1, P1 1-6, P2 6-9 | 6, 9, 1 | 2.33 | 5.33 |
| SJF (same workload) | P3 0-1, P2 1-4, P1 4-9 | 9, 4, 1 | 1.67 | 4.67 |

P1 and P2 both have priority 2 and arrive together, so input order decides: P1 first.

## TC6 - Single process

`P1(3,5,1)` - every algorithm (Round Robin with q=2):
`IDLE 0-3, P1 3-8`. Completion 8, TAT 5, WT 0. Utilization 5/8 = **62.50 %**, throughput 1/8 = **0.1250**.

## TC7 - Round Robin with different time quanta

`P1(0,5,1)  P2(0,3,1)  P3(0,1,1)`

| Quantum | Gantt chart | Completion (P1,P2,P3) | Avg WT | Avg TAT |
|---|---|---|---|---|
| 1 | P1 0-1, P2 1-2, P3 2-3, P1 3-4, P2 4-5, P1 5-6, P2 6-7, P1 7-9 | 9, 7, 3 | 3.33 | 6.33 |
| 2 | P1 0-2, P2 2-4, P3 4-5, P1 5-7, P2 7-8, P1 8-9 | 9, 8, 5 | 4.33 | 7.33 |
| 10 | P1 0-5, P2 5-8, P3 8-9 (behaves like FCFS) | 5, 8, 9 | 4.33 | 7.33 |

## TC8 - Invalid input

Rejected by the GUI with a clear message **and** by every C engine (JSON `{"error": ...}`, exit code 1).

| Input | Expected result |
|---|---|
| Empty Process ID | "Process ID is required." |
| ID containing spaces or `;` | "Process ID may contain only letters, digits, '_' and '-'" |
| Duplicate ID (also `p1` vs `P1` in the GUI) | "Process ID 'P1' already exists. IDs must be unique." |
| Negative arrival time | "Arrival time cannot be negative." |
| Burst time 0 or negative | "Burst time must be a positive whole number (at least 1)." |
| Decimal or text values (`2.5`, `high`) | "... must be a whole number" |
| Negative priority | "Priority cannot be negative (0 is the highest priority)." |
| Values above 10000 | "... cannot be larger than 10000." |
| Round Robin quantum 0, negative or text | "Time quantum must be at least 1." |
| Run with an empty process list | Warning dialog "Add at least one process" |

## Running the tests

```bash
make test          # builds the C engines, then runs 75 automated checks
```

Expected final line: `75 passed, 0 failed`.

## Manual GUI checklist

1. Start the GUI, click **Sample** (loads TC1), choose **FCFS**, click **Run Simulation** -> tiles show 5.75 / 11.25 / 5.75 / 100.00% / 0.1818 / 22 and the Gantt chart has four blocks.
2. Choose **Round Robin**, quantum 2 -> Avg waiting 9.75, Avg turnaround 15.25, twelve Gantt blocks.
3. Select a row in the process table, change its burst time, click **Update** -> the table changes and old results are cleared.
4. Click **Compare Algorithms** -> four-row table, four bar charts, SJF highlighted as best for waiting/turnaround.
5. Click **Reset** -> Remaining column returns to the burst times.
