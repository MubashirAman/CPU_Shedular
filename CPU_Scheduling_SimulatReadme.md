# CPU Scheduling Simulator

A desktop application that simulates how an operating system schedules processes on the CPU.
Developed for the **Operating Systems Lab** (BS Computer Science, Namal University Mianwali) and built for **Parrot OS / Debian-based Linux**.

The scheduling algorithms are implemented in **C**; the graphical interface is written in **Python 3 + Tkinter**.
Python sends the process list to the compiled C programs and receives the schedule back as **JSON**.

| Simulator | Comparison |
|---|---|
| ![Simulator](docs/simulator_rr.png) | ![Comparison](docs/comparison.png) |

## 1. Objectives

- Demonstrate FCFS, SJF, Round Robin and Priority scheduling.
- Visualise CPU execution with a Gantt chart, including idle time and preemption.
- Calculate completion, turnaround and waiting time, CPU utilization and throughput.
- Compare algorithms on the same workload and discuss trade-offs honestly.

## 2. Features

- Process management: add, update (edit), remove, clear all, load a sample; duplicate-ID and bad-input protection.
- Four algorithms: FCFS, non-preemptive SJF, Round Robin (user time quantum), non-preemptive Priority.
- Results dashboard: per-process completion / turnaround / waiting time plus average waiting, average turnaround, average response, CPU utilization, throughput.
- Gantt chart: one coloured block per execution segment, process IDs inside blocks, start/end time axis, idle intervals, hover details, horizontal scrolling for long timelines.
- Algorithm comparison: table, four bar charts and a written analysis (best result per metric, ties reported honestly, no "always best" claim).
- Remaining Time column that reflects the simulation state; **Reset** restores it.
- Clean sidebar dashboard UI; helpful error messages.

## 3. Technologies

| Part | Technology |
|---|---|
| OS | Parrot OS (Debian based Linux) |
| Scheduling engines | C (C11), GCC, Makefile |
| GUI | Python 3, Tkinter / ttk (standard library only) |
| Integration | `subprocess` (data via stdin, results as JSON via stdout) |

## 4. Project structure

```
CPU_Scheduling_Simulator/
├── src/                  C scheduling engines
│   ├── fcfs.c
│   ├── sjf.c
│   ├── round_robin.c
│   └── priority.c
├── include/scheduler.h   shared C code: structs, input validation, Gantt merge, JSON output
├── gui/
│   ├── app.py            main window, sidebar, help page   <- entry point
│   ├── dashboard.py      simulator page
│   ├── process_manager.py process model + validation + process panel
│   ├── gantt_chart.py    Gantt chart widget
│   ├── comparison.py     comparison page (table, charts, analysis)
│   ├── scheduler_bridge.py  builds and runs the C programs (subprocess)
│   └── theme.py          colours, fonts, custom widgets
├── tests/
│   ├── run_tests.py      75 automated checks with hand-calculated expectations
│   └── test_cases.md     test cases, hand calculations, manual GUI checklist
├── outputs/              sample JSON output of each engine
├── docs/                 screenshots
├── Makefile  run.sh  requirements.txt  README.md
```

## 5. Installation on Parrot OS

```bash
sudo apt update
sudo apt install -y build-essential python3 python3-tk
```

`build-essential` provides GCC and make; `python3-tk` provides Tkinter. No `pip` packages are needed.

## 6. Compilation

```bash
cd CPU_Scheduling_Simulator
make            # builds bin/fcfs bin/sjf bin/round_robin bin/priority
```

(The GUI also compiles the engines automatically on first start if `bin/` is missing or out of date.)

## 7. Running

```bash
make run              # build + start the GUI
# or
./run.sh
# or
python3 gui/app.py
```

If `./run.sh` is not executable: `chmod +x run.sh`.

Run the tests: `make test`   Clean: `make clean`

### Quick start in the GUI

1. Click **Sample** to load four example processes (or add your own with the form).
2. Pick an algorithm (enter a quantum for Round Robin) and click **Run Simulation**.
3. Click **Compare Algorithms** to run all four on the same processes.

### Using the C engines directly

```bash
printf '4 2\nP1 0 5 2\nP2 1 3 4\nP3 2 8 1\nP4 3 6 3\n' | ./bin/round_robin
```

Input format: first line `count quantum` (quantum used only by Round Robin, otherwise 0),
then one line per process `pid arrival burst priority`.

## 8. Conventions

- The timeline starts at **t = 0**; if no process has arrived the CPU is **IDLE** (shown in the Gantt chart).
- **Priority: lower number = higher priority** (0 is the most urgent).
- **Tie-breaking:** earlier arrival time first, then input order.
- Round Robin: processes that arrive during a slice (or exactly when it ends) are queued **before** the preempted process.
- TAT = Completion - Arrival; WT = TAT - Burst; Response = first CPU time - Arrival.
- CPU utilization = busy time / total time (0 to last completion); throughput = processes / total time.
- Limits: up to 100 processes; arrival, burst, priority and quantum up to 10000; process IDs of 1-16 characters (`A-Z a-z 0-9 _ -`).

## 9. Algorithms

| Algorithm | Type | Selection rule | Strengths | Weaknesses |
|---|---|---|---|---|
| **FCFS** | Non-preemptive | Earliest arrival | Simple, no starvation | Convoy effect; poor average waiting time |
| **SJF** | Non-preemptive | Shortest burst among arrived processes | Minimises average waiting time (non-preemptive) | Needs burst estimates; long jobs may starve |
| **Round Robin** | Preemptive | FIFO queue, fixed quantum | Fair, good response time | Context-switch overhead; quantum choice matters |
| **Priority** | Non-preemptive | Best priority among arrived processes | Favours important work | Low priority processes may starve |

## 10. Test cases and expected outputs

See [`tests/test_cases.md`](tests/test_cases.md) for the hand calculations. Summary for the sample workload
`P1(0,5,2) P2(1,3,4) P3(2,8,1) P4(3,6,3)` (arrival, burst, priority):

| Algorithm | Avg waiting | Avg turnaround | CPU utilization | Throughput |
|---|---|---|---|---|
| FCFS | 5.75 | 11.25 | 100.00 % | 0.1818 |
| SJF | 5.25 | 10.75 | 100.00 % | 0.1818 |
| Round Robin (q=2) | 9.75 | 15.25 | 100.00 % | 0.1818 |
| Priority | 7.75 | 13.25 | 100.00 % | 0.1818 |

Other covered cases: simultaneous arrivals, idle periods (46.15 % utilization), equal bursts, equal priorities,
single process, Round Robin with quantum 1 / 2 / 10, and invalid input.
`make test` reports `75 passed, 0 failed`.

## 11. Operating Systems concepts demonstrated

- **CPU scheduler / dispatcher:** choosing which ready process gets the CPU next.
- **Ready queue:** FIFO queue in Round Robin; arrived-set selection in SJF and Priority.
- **Preemptive vs non-preemptive scheduling:** Round Robin preempts at the quantum, the others run to completion.
- **Scheduling criteria:** CPU utilization, throughput, turnaround time, waiting time and response time.
- **Trade-offs and starvation:** SJF and Priority can starve processes; Round Robin trades waiting time for responsiveness.
- **CPU idle time:** the CPU is idle when no process is ready, visible in the Gantt chart.
- **Context switches:** every block boundary in the Round Robin Gantt chart is a context switch; a small quantum increases them.
- **Process isolation / IPC:** the GUI and the schedulers are separate programs that communicate through standard input/output, like a small pipe-based design.

## 12. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'tkinter'` | `sudo apt install python3-tk` |
| `gcc: command not found` / `make: command not found` | `sudo apt install build-essential` |
| Window does not open over SSH | Use a graphical session or `ssh -X` |
| "Could not build the C scheduling engines" | Run `make` in a terminal and read the compiler message |
