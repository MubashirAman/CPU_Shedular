"""Bridge between the Python GUI and the compiled C scheduling engines.

Process data is sent to the C programs through STDIN (never through a shell
command line, so there is no injection risk) and results come back as JSON.
"""
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN_DIR = ROOT / "bin"
SRC_DIR = ROOT / "src"
HEADER = ROOT / "include" / "scheduler.h"

ALGORITHMS = {
    "FCFS": "fcfs",
    "SJF": "sjf",
    "Round Robin": "round_robin",
    "Priority": "priority",
}


class SchedulerError(Exception):
    """Raised when building or running a C scheduling engine fails."""


def _binary(name):
    return BIN_DIR / name


def needs_build():
    newest_header = HEADER.stat().st_mtime if HEADER.exists() else 0
    for exe in ALGORITHMS.values():
        binary, source = _binary(exe), SRC_DIR / f"{exe}.c"
        if not binary.exists():
            return True
        if source.exists() and max(source.stat().st_mtime, newest_header) > binary.stat().st_mtime:
            return True
    return False


def build():
    """Compile the C engines (uses `make`, falls back to calling gcc directly)."""
    if shutil.which("gcc") is None:
        raise SchedulerError("GCC was not found. Install it with:  sudo apt install build-essential")
    try:
        if shutil.which("make"):
            cmd = ["make", "-C", str(ROOT), "all"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                raise SchedulerError("Compilation failed:\n" + (proc.stderr or proc.stdout))
        else:
            BIN_DIR.mkdir(exist_ok=True)
            for exe in ALGORITHMS.values():
                cmd = ["gcc", "-std=c11", "-Wall", "-Wextra", "-O2", f"-I{ROOT / 'include'}",
                       "-o", str(_binary(exe)), str(SRC_DIR / f"{exe}.c")]
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                if proc.returncode != 0:
                    raise SchedulerError(f"Compilation of {exe}.c failed:\n{proc.stderr}")
    except subprocess.TimeoutExpired:
        raise SchedulerError("Compilation timed out.")
    except OSError as exc:
        raise SchedulerError(f"Could not start the compiler: {exc}")


def ensure_built():
    if needs_build():
        build()


def run_algorithm(algorithm, processes, quantum=None, timeout=20):
    """Run one algorithm and return the decoded JSON result (a dict).

    processes: iterable of objects with pid, arrival, burst and priority.
    quantum:   required (>= 1) for Round Robin, ignored otherwise.
    """
    if algorithm not in ALGORITHMS:
        raise SchedulerError(f"Unknown algorithm: {algorithm}")
    processes = list(processes)
    if not processes:
        raise SchedulerError("There are no processes to schedule.")
    if algorithm == "Round Robin" and (quantum is None or quantum < 1):
        raise SchedulerError("Round Robin needs a time quantum of at least 1.")

    ensure_built()
    lines = [f"{len(processes)} {quantum if algorithm == 'Round Robin' else 0}"]
    for p in processes:
        lines.append(f"{p.pid} {int(p.arrival)} {int(p.burst)} {int(p.priority)}")
    payload = "\n".join(lines) + "\n"

    try:
        proc = subprocess.run([str(_binary(ALGORITHMS[algorithm]))], input=payload,
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SchedulerError(f"{algorithm} engine timed out.")
    except OSError as exc:
        raise SchedulerError(f"Could not run the {algorithm} engine: {exc}")

    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        detail = (proc.stderr or proc.stdout or "no output").strip()[:300]
        raise SchedulerError(f"The {algorithm} engine returned unreadable output ({detail}).")
    if "error" in data:
        raise SchedulerError(data["error"])
    if proc.returncode != 0:
        raise SchedulerError(f"The {algorithm} engine exited with code {proc.returncode}.")
    return data
