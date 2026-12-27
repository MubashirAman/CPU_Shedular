/*
 * round_robin.c - Round Robin (preemptive, fixed time quantum).
 *
 * Ready queue is FIFO. Convention used when events coincide: processes that
 * arrive DURING or exactly AT the end of a time slice are queued BEFORE the
 * preempted process is put back at the tail.
 * Build: gcc -Iinclude -o bin/round_robin src/round_robin.c
 */
#include "scheduler.h"

static int queue_buf[MAX_PROCESSES];
static int q_head = 0, q_count = 0;

static void push(int i) { queue_buf[(q_head + q_count++) % MAX_PROCESSES] = i; }
static int  pop(void)   { int i = queue_buf[q_head]; q_head = (q_head + 1) % MAX_PROCESSES; q_count--; return i; }

int main(void)
{
    Process p[MAX_PROCESSES];
    int idx[MAX_PROCESSES];
    int quantum = 0;
    int n = read_input(p, &quantum, 1);

    sort_by_arrival(p, n, idx);

    int t = 0, next = 0, finished = 0;
    while (finished < n) {
        while (next < n && p[idx[next]].arrival <= t)       /* admit arrivals */
            push(idx[next++]);

        if (q_count == 0) {                                  /* CPU idle */
            int arrival = p[idx[next]].arrival;              /* next < n is guaranteed */
            add_segment("IDLE", t, arrival, 1);
            t = arrival;
            continue;
        }

        int i = pop();
        Process *x = &p[i];
        if (x->start < 0) x->start = t;                      /* first CPU access */

        int slice = x->remaining < quantum ? x->remaining : quantum;
        add_segment(x->pid, t, t + slice, 0);
        t += slice;
        x->remaining -= slice;

        while (next < n && p[idx[next]].arrival <= t)        /* arrivals during slice */
            push(idx[next++]);

        if (x->remaining > 0) {
            push(i);                                         /* preempted: back of queue */
        } else {
            x->completion = t;
            x->done = 1;
            finished++;
        }
    }

    print_result("Round Robin", quantum, p, n);
    return 0;
}
