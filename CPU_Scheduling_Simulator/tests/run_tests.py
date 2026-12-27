#!/usr/bin/env python3
"""Automated tests for the C scheduling engines and the GUI input validation.

Expected values were calculated BY HAND (see tests/test_cases.md), not copied
from the program output.   Run:  make test     or     python3 tests/run_tests.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gui"))

BIN = ROOT / "bin"
EXE = {"FCFS": "fcfs", "SJF": "sjf", "RR": "round_robin", "PRIORITY": "priority"}


def run_engine(algo, quantum, procs, raw=None):
    if raw is None:
        raw = f"{len(procs)} {quantum}\n" + "".join(f"{a} {b} {c} {d}\n" for a, b, c, d in procs)
    out = subprocess.run([str(BIN / EXE[algo])], input=raw, capture_output=True, text=True, timeout=10)
    return out.returncode, json.loads(out.stdout)


# --- workloads: (pid, arrival, burst, priority) -------------------------------------
W_MIXED = [("P1", 0, 5, 2), ("P2", 1, 3, 4), ("P3", 2, 8, 1), ("P4", 3, 6, 3)]      # different arrivals
W_SIMUL = [("P1", 0, 6, 3), ("P2", 0, 2, 1), ("P3", 0, 4, 2)]                          # arrive together
W_IDLE = [("P1", 2, 3, 1), ("P2", 10, 2, 1), ("P3", 11, 1, 1)]                         # idle gaps
W_EQBURST = [("P1", 0, 4, 1), ("P2", 0, 4, 1), ("P3", 1, 4, 1)]                        # equal bursts
W_EQPRIO = [("P1", 0, 5, 2), ("P2", 0, 3, 2), ("P3", 0, 1, 1)]                         # equal priorities
W_SINGLE = [("P1", 3, 5, 1)]                                                           # single process
W_RRQ = [("P1", 0, 5, 1), ("P2", 0, 3, 1), ("P3", 0, 1, 1)]                            # quantum study

# case: (name, algo, quantum, workload, expected completion times, avg waiting, avg turnaround, gantt, extra)
CASES = [
    ("TC1 FCFS  mixed arrivals", "FCFS", 0, W_MIXED, dict(P1=5, P2=8, P3=16, P4=22), 5.75, 11.25,
     [("P1", 0, 5), ("P2", 5, 8), ("P3", 8, 16), ("P4", 16, 22)], dict(cpu_utilization=100.0, throughput=0.1818)),
    ("TC1 SJF   mixed arrivals", "SJF", 0, W_MIXED, dict(P1=5, P2=8, P3=22, P4=14), 5.25, 10.75,
     [("P1", 0, 5), ("P2", 5, 8), ("P4", 8, 14), ("P3", 14, 22)], {}),
    ("TC1 PRIO  mixed arrivals", "PRIORITY", 0, W_MIXED, dict(P1=5, P2=22, P3=13, P4=19), 7.75, 13.25,
     [("P1", 0, 5), ("P3", 5, 13), ("P4", 13, 19), ("P2", 19, 22)], {}),
    ("TC1 RR q=2 mixed arrivals", "RR", 2, W_MIXED, dict(P1=14, P2=11, P3=22, P4=20), 9.75, 15.25,
     [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 6), ("P1", 6, 8), ("P4", 8, 10), ("P2", 10, 11),
      ("P3", 11, 13), ("P1", 13, 14), ("P4", 14, 16), ("P3", 16, 18), ("P4", 18, 20), ("P3", 20, 22)], {}),

    ("TC2 FCFS  simultaneous", "FCFS", 0, W_SIMUL, dict(P1=6, P2=8, P3=12), 4.67, 8.67,
     [("P1", 0, 6), ("P2", 6, 8), ("P3", 8, 12)], {}),
    ("TC2 SJF   simultaneous", "SJF", 0, W_SIMUL, dict(P1=12, P2=2, P3=6), 2.67, 6.67,
     [("P2", 0, 2), ("P3", 2, 6), ("P1", 6, 12)], {}),
    ("TC2 PRIO  simultaneous", "PRIORITY", 0, W_SIMUL, dict(P1=12, P2=2, P3=6), 2.67, 6.67,
     [("P2", 0, 2), ("P3", 2, 6), ("P1", 6, 12)], {}),
    ("TC2 RR q=3 simultaneous", "RR", 3, W_SIMUL, dict(P1=11, P2=5, P3=12), 5.33, 9.33,
     [("P1", 0, 3), ("P2", 3, 5), ("P3", 5, 8), ("P1", 8, 11), ("P3", 11, 12)], {}),

    *[(f"TC3 {a:<8} idle periods", a, 2 if a == "RR" else 0, W_IDLE, dict(P1=5, P2=12, P3=13), 0.33, 2.33,
       [("IDLE", 0, 2), ("P1", 2, 5), ("IDLE", 5, 10), ("P2", 10, 12), ("P3", 12, 13)],
       dict(cpu_utilization=46.15, throughput=0.2308)) for a in ("FCFS", "SJF", "PRIORITY", "RR")],

    ("TC4 FCFS  equal bursts", "FCFS", 0, W_EQBURST, dict(P1=4, P2=8, P3=12), 3.67, 7.67,
     [("P1", 0, 4), ("P2", 4, 8), ("P3", 8, 12)], {}),
    ("TC4 SJF   equal bursts", "SJF", 0, W_EQBURST, dict(P1=4, P2=8, P3=12), 3.67, 7.67,
     [("P1", 0, 4), ("P2", 4, 8), ("P3", 8, 12)], {}),
    ("TC4 PRIO  equal bursts/prios", "PRIORITY", 0, W_EQBURST, dict(P1=4, P2=8, P3=12), 3.67, 7.67,
     [("P1", 0, 4), ("P2", 4, 8), ("P3", 8, 12)], {}),

    ("TC5 PRIO  equal priorities", "PRIORITY", 0, W_EQPRIO, dict(P3=1, P1=6, P2=9), 2.33, 5.33,
     [("P3", 0, 1), ("P1", 1, 6), ("P2", 6, 9)], {}),
    ("TC5 SJF   same workload", "SJF", 0, W_EQPRIO, dict(P3=1, P2=4, P1=9), 1.67, 4.67,
     [("P3", 0, 1), ("P2", 1, 4), ("P1", 4, 9)], {}),

    *[(f"TC6 {a:<8} single process", a, 2 if a == "RR" else 0, W_SINGLE, dict(P1=8), 0.0, 5.0,
       [("IDLE", 0, 3), ("P1", 3, 8)], dict(cpu_utilization=62.5, throughput=0.125))
      for a in ("FCFS", "SJF", "PRIORITY", "RR")],

    ("TC7 RR q=1", "RR", 1, W_RRQ, dict(P1=9, P2=7, P3=3), 3.33, 6.33,
     [("P1", 0, 1), ("P2", 1, 2), ("P3", 2, 3), ("P1", 3, 4), ("P2", 4, 5), ("P1", 5, 6), ("P2", 6, 7), ("P1", 7, 9)], {}),
    ("TC7 RR q=2", "RR", 2, W_RRQ, dict(P1=9, P2=8, P3=5), 4.33, 7.33,
     [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P1", 5, 7), ("P2", 7, 8), ("P1", 8, 9)], {}),
    ("TC7 RR q=10 (acts like FCFS)", "RR", 10, W_RRQ, dict(P1=5, P2=8, P3=9), 4.33, 7.33,
     [("P1", 0, 5), ("P2", 5, 8), ("P3", 8, 9)], {}),
]

# invalid raw inputs that every engine must reject (exit code 1 + JSON error)
BAD_INPUTS = [
    ("zero burst time", "1 0\nP1 0 0 1\n"),
    ("negative arrival", "1 0\nP1 -1 3 1\n"),
    ("negative priority", "1 0\nP1 0 3 -2\n"),
    ("duplicate PID", "2 0\nP1 0 3 1\nP1 1 2 1\n"),
    ("missing record", "2 0\nP1 0 3 1\n"),
    ("process count zero", "0 0\n"),
    ("illegal PID characters", "1 0\nP;1 0 3 1\n"),
    ("empty input", ""),
    ("text instead of numbers", "1 0\nP1 a b c\n"),
]


def main():
    passed = failed = 0

    def check(name, ok, detail=""):
        nonlocal passed, failed
        if ok:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}  {detail}")

    print("== Scheduling engines (hand-verified expectations) ==")
    for name, algo, quantum, procs, ct, awt, atat, gantt, extra in CASES:
        code, res = run_engine(algo, quantum, procs)
        got_ct = {p["pid"]: p["completion"] for p in res.get("processes", [])}
        got_gantt = [(s["pid"], s["start"], s["end"]) for s in res.get("gantt", [])]
        m = res.get("metrics", {})
        ok = (code == 0 and got_ct == ct and abs(m["avg_waiting"] - awt) < 0.011
              and abs(m["avg_turnaround"] - atat) < 0.011 and got_gantt == gantt
              and all(abs(m[k] - v) < 0.0051 for k, v in extra.items()))
        check(name, ok, f"\n    got ct={got_ct} wt={m.get('avg_waiting')} tat={m.get('avg_turnaround')} gantt={got_gantt}")

    print("== Invalid input is rejected by every C engine ==")
    for label, raw in BAD_INPUTS:
        for algo in EXE:
            q = "0"
            code, res = run_engine(algo, 0, [], raw=raw)
            check(f"{algo:<8} rejects {label}", code == 1 and "error" in res)
    for label, raw in (("RR quantum 0", "1 0\nP1 0 3 1\n"), ("RR quantum -3", "1 -3\nP1 0 3 1\n")):
        code, res = run_engine("RR", 0, [], raw=raw)
        check(f"RR       rejects {label}", code == 1 and "error" in res)

    print("== GUI input validation (ProcessManager) ==")
    from process_manager import ProcessManager

    def rejects(*fields, setup=None):
        mgr = ProcessManager()
        if setup:
            mgr.add(*setup)
        try:
            mgr.add(*fields)
        except ValueError:
            return True
        return False

    check("accepts valid process", not rejects("P1", "0", "5", "1"))
    check("rejects empty ID", rejects("", "0", "5", "1"))
    check("rejects ID with spaces", rejects("P 1", "0", "5", "1"))
    check("rejects duplicate ID", rejects("P1", "0", "5", "1", setup=("P1", "0", "3", "1")))
    check("rejects duplicate ID (case-insensitive)", rejects("p1", "0", "5", "1", setup=("P1", "0", "3", "1")))
    check("rejects negative arrival", rejects("P1", "-1", "5", "1"))
    check("rejects zero burst", rejects("P1", "0", "0", "1"))
    check("rejects negative burst", rejects("P1", "0", "-4", "1"))
    check("rejects decimal burst", rejects("P1", "0", "2.5", "1"))
    check("rejects text priority", rejects("P1", "0", "5", "high"))
    check("rejects negative priority", rejects("P1", "0", "5", "-1"))
    check("rejects blank arrival", rejects("P1", "", "5", "1"))
    check("rejects huge burst", rejects("P1", "0", "99999999", "1"))

    print(f"\n{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
