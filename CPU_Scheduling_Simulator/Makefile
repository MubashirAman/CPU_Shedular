# CPU Scheduling Simulator - build system (Parrot OS / Debian / any Linux with GCC)
#   make          build all four C scheduling engines into ./bin
#   make run      build, then launch the GUI
#   make test     build, then run the automated test-suite
#   make clean    remove compiled binaries

CC      = gcc
CFLAGS  = -std=c11 -Wall -Wextra -O2 -Iinclude
BIN     = bin
TARGETS = $(BIN)/fcfs $(BIN)/sjf $(BIN)/round_robin $(BIN)/priority

.PHONY: all run test clean

all: $(TARGETS)

$(BIN)/%: src/%.c include/scheduler.h | $(BIN)
	$(CC) $(CFLAGS) -o $@ $<

$(BIN):
	mkdir -p $(BIN)

run: all
	python3 gui/app.py

test: all
	python3 tests/run_tests.py

clean:
	rm -rf $(BIN)
