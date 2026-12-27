/*
 * sjf.c - Shortest Job First (non-preemptive).
 * When the CPU becomes free, run the ARRIVED process with the smallest burst.
 * Ties: earlier arrival, then input order.
 * Build: gcc -Iinclude -o bin/sjf src/sjf.c
 */
#include <limits.h>
#include "scheduler.h"

int main(void)
{
    Process p[MAX_PROCESSES];
    int quantum = 0;
    int n = read_input(p, &quantum, 0);

    int t = 0, finished = 0;
    while (finished < n) {
        int best = -1;
        for (int i = 0; i < n; i++) {
            if (p[i].done || p[i].arrival > t) continue;
            if (best < 0 ||
                p[i].burst < p[best].burst ||
                (p[i].burst == p[best].burst && p[i].arrival < p[best].arrival))
                best = i;                /* strict '<' keeps input order on full ties */
        }

        if (best < 0) {                  /* nobody ready: jump to next arrival */
            int next = INT_MAX;
            for (int i = 0; i < n; i++)
                if (!p[i].done && p[i].arrival < next) next = p[i].arrival;
            add_segment("IDLE", t, next, 1);
            t = next;
            continue;
        }

        Process *x = &p[best];
        x->start = t;
        t += x->burst;
        x->completion = t;
        x->remaining  = 0;
        x->done       = 1;
        add_segment(x->pid, x->start, t, 0);
        finished++;
    }

    print_result("SJF", 0, p, n);
    return 0;
}
