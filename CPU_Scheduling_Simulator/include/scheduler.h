/*
 * scheduler.h - shared code for the CPU scheduling engines.
 *
 * Every algorithm program (fcfs, sjf, round_robin, priority) reads the same
 * text format from STDIN and writes one JSON document to STDOUT.
 *
 * INPUT FORMAT (whitespace separated)
 *     <count> <quantum>
 *     <pid> <arrival> <burst> <priority>      (repeated <count> times)
 *   'quantum' is only used by Round Robin (must be >= 1 there); other
 *   algorithms ignore it (pass 0).
 *
 * CONVENTIONS
 *   - The timeline always starts at t = 0. If no process has arrived yet the
 *     CPU is IDLE.
 *   - Priority: a LOWER number means a HIGHER priority (0 is the highest).
 *   - Ties are broken by earlier arrival time, then by input order.
 *
 * On any input problem the program prints {"error":"..."} and exits with 1.
 */
#ifndef SCHEDULER_H
#define SCHEDULER_H

#include <ctype.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_PROCESSES 100
#define PID_MAX_LEN   17      /* 16 characters + terminating NUL */
#define MAX_VALUE     10000   /* upper bound for arrival/burst/priority/quantum */
#define MAX_SEGMENTS  20000   /* upper bound for Gantt chart segments */

#define SCHED_UNUSED __attribute__((unused))

typedef struct {
    char pid[PID_MAX_LEN];
    int  arrival;
    int  burst;
    int  priority;
    int  remaining;   /* CPU time still needed */
    int  start;       /* first time on the CPU, -1 until scheduled */
    int  completion;
    int  turnaround;
    int  waiting;
    int  response;
    int  done;
} Process;

typedef struct {
    char pid[PID_MAX_LEN];
    int  start;
    int  end;
    int  idle;        /* 1 = CPU idle interval */
} Segment;

static Segment g_segments[MAX_SEGMENTS];
static int     g_segment_count = 0;

/* Print a JSON error object and terminate. Messages must not contain quotes. */
__attribute__((noreturn, format(printf, 1, 2)))
static void fail(const char *fmt, ...)
{
    va_list ap;
    printf("{\"error\":\"");
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
    printf("\"}\n");
    exit(1);
}

/* Read and validate the whole input. Returns the process count. */
static int read_input(Process *p, int *quantum, int need_quantum)
{
    int n = 0, q = 0;

    if (scanf("%d %d", &n, &q) != 2)
        fail("Malformed input: expected header 'count quantum'");
    if (n < 1 || n > MAX_PROCESSES)
        fail("Process count must be between 1 and %d", MAX_PROCESSES);
    if (need_quantum && (q < 1 || q > MAX_VALUE))
        fail("Time quantum must be between 1 and %d", MAX_VALUE);

    for (int i = 0; i < n; i++) {
        char pid[64];
        int arrival, burst, priority;

        if (scanf("%63s %d %d %d", pid, &arrival, &burst, &priority) != 4)
            fail("Malformed record for process number %d", i + 1);

        size_t len = strlen(pid);
        if (len < 1 || len >= PID_MAX_LEN)
            fail("Process number %d: ID must be 1 to %d characters", i + 1, PID_MAX_LEN - 1);
        for (size_t k = 0; k < len; k++) {
            unsigned char ch = (unsigned char)pid[k];
            if (!isalnum(ch) && ch != '_' && ch != '-')
                fail("Process number %d: ID may only contain letters, digits, _ and -", i + 1);
        }
        if (arrival < 0 || arrival > MAX_VALUE)
            fail("Process %s: arrival time must be between 0 and %d", pid, MAX_VALUE);
        if (burst < 1 || burst > MAX_VALUE)
            fail("Process %s: burst time must be between 1 and %d", pid, MAX_VALUE);
        if (priority < 0 || priority > MAX_VALUE)
            fail("Process %s: priority must be between 0 and %d", pid, MAX_VALUE);
        for (int j = 0; j < i; j++)
            if (strcmp(p[j].pid, pid) == 0)
                fail("Duplicate process ID %s", pid);

        memset(&p[i], 0, sizeof p[i]);
        strcpy(p[i].pid, pid);
        p[i].arrival   = arrival;
        p[i].burst     = burst;
        p[i].priority  = priority;
        p[i].remaining = burst;
        p[i].start     = -1;
    }
    *quantum = q;
    return n;
}

/* Stable ordering of process indices by arrival time (ties: input order). */
SCHED_UNUSED static void sort_by_arrival(const Process *p, int n, int *idx)
{
    for (int i = 0; i < n; i++) idx[i] = i;
    for (int i = 1; i < n; i++) {
        int key = idx[i], j = i - 1;
        while (j >= 0 && p[idx[j]].arrival > p[key].arrival) {
            idx[j + 1] = idx[j];
            j--;
        }
        idx[j + 1] = key;
    }
}

/* Append a Gantt segment, merging it with the previous one when contiguous. */
static void add_segment(const char *pid, int start, int end, int idle)
{
    if (end <= start) return;
    if (g_segment_count > 0) {
        Segment *last = &g_segments[g_segment_count - 1];
        if (last->idle == idle && last->end == start &&
            (idle || strcmp(last->pid, pid) == 0)) {
            last->end = end;
            return;
        }
    }
    if (g_segment_count >= MAX_SEGMENTS)
        fail("Too many Gantt segments (limit %d); use a larger time quantum", MAX_SEGMENTS);
    Segment *s = &g_segments[g_segment_count++];
    strcpy(s->pid, idle ? "IDLE" : pid);
    s->start = start;
    s->end   = end;
    s->idle  = idle;
}

/* Compute metrics and print the complete JSON result. */
static void print_result(const char *algorithm, int quantum, Process *p, int n)
{
    long busy = 0;
    int total = 0;
    double sum_w = 0, sum_t = 0, sum_r = 0;

    for (int i = 0; i < n; i++) {
        if (!p[i].done)
            fail("Internal error: process %s never finished", p[i].pid);
        p[i].turnaround = p[i].completion - p[i].arrival;
        p[i].waiting    = p[i].turnaround - p[i].burst;
        p[i].response   = p[i].start - p[i].arrival;
        busy  += p[i].burst;
        if (p[i].completion > total) total = p[i].completion;
        sum_w += p[i].waiting;
        sum_t += p[i].turnaround;
        sum_r += p[i].response;
    }

    printf("{\"algorithm\":\"%s\",", algorithm);
    if (quantum > 0) printf("\"quantum\":%d,", quantum);
    else             printf("\"quantum\":null,");

    printf("\"processes\":[");
    for (int i = 0; i < n; i++) {
        printf("%s{\"pid\":\"%s\",\"arrival\":%d,\"burst\":%d,\"priority\":%d,"
               "\"start\":%d,\"completion\":%d,\"turnaround\":%d,"
               "\"waiting\":%d,\"response\":%d}",
               i ? "," : "", p[i].pid, p[i].arrival, p[i].burst, p[i].priority,
               p[i].start, p[i].completion, p[i].turnaround,
               p[i].waiting, p[i].response);
    }

    printf("],\"gantt\":[");
    for (int i = 0; i < g_segment_count; i++) {
        printf("%s{\"pid\":\"%s\",\"start\":%d,\"end\":%d,\"idle\":%s}",
               i ? "," : "", g_segments[i].pid, g_segments[i].start,
               g_segments[i].end, g_segments[i].idle ? "true" : "false");
    }

    printf("],\"metrics\":{\"avg_waiting\":%.2f,\"avg_turnaround\":%.2f,"
           "\"avg_response\":%.2f,\"cpu_utilization\":%.2f,"
           "\"throughput\":%.4f,\"total_time\":%d,\"busy_time\":%ld}}\n",
           sum_w / n, sum_t / n, sum_r / n,
           100.0 * (double)busy / total, (double)n / total, total, busy);
}

#endif /* SCHEDULER_H */
