/*
 * fcfs.c - First Come First Served (non-preemptive).
 * Processes run in order of arrival; ties keep input order.
 * Build: gcc -Iinclude -o bin/fcfs src/fcfs.c
 */
#include "scheduler.h"

int main(void)
{
    Process p[MAX_PROCESSES];
    int idx[MAX_PROCESSES];
    int quantum = 0;
    int n = read_input(p, &quantum, 0);

    sort_by_arrival(p, n, idx);

    int t = 0;
    for (int k = 0; k < n; k++) {
        Process *x = &p[idx[k]];
        if (t < x->arrival) {                       /* CPU idle until it arrives */
            add_segment("IDLE", t, x->arrival, 1);
            t = x->arrival;
        }
        x->start = t;
        t += x->burst;
        x->completion = t;
        x->remaining  = 0;
        x->done       = 1;
        add_segment(x->pid, x->start, t, 0);
    }

    print_result("FCFS", 0, p, n);
    return 0;
}
