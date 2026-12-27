/*
 * priority.c - Priority Scheduling (non-preemptive).
 * LOWER number = HIGHER priority (0 is the most urgent).
 * When the CPU becomes free, run the ARRIVED process with the best priority.
 * Ties: earlier arrival, then input order.
 * Build: gcc -Iinclude -o bin/priority src/priority.c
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
                p[i].priority < p[best].priority ||
                (p[i].priority == p[best].priority && p[i].arrival < p[best].arrival))
                best = i;
        }

        if (best < 0) {                  /* CPU idle until next arrival */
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

    print_result("Priority", 0, p, n);
    return 0;
}
