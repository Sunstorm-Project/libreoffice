"""Compare confirmed idle intervals using guest counters only."""
import sys
from itertools import groupby
from pathlib import Path

def report(path):
    rows = [list(map(int, line.split())) for line in path.read_text().splitlines()[1:]]
    intervals = []
    for _, group in groupby(rows, key=lambda row: row[-1]):
        run = list(group)
        a, b = run[0], run[-1]
        dt = b[0] - a[0]
        if dt >= 10 and sum(b[4:6]) - sum(a[4:6]) < 20 * dt:
            intervals.append((a, b))
    if not intervals:
        raise SystemExit(f"Check screenshots and intervals before assigning labels: {[(a[0]-rows[0][0],b[0]-rows[0][0]) for a,b in intervals]}")
    print("interval idle_start_s idle_end_s heap_KiB RSS_KiB CPU_delta_ms major_delta")
    cpu = faults = 0
    for label, (a, b) in enumerate(intervals, 1):
        print(label, a[0]-rows[0][0], b[0]-rows[0][0], a[3], a[1], sum(a[4:6])-cpu, a[-1]-faults)
        cpu, faults = sum(b[4:6]), b[-1]

if __name__ == "__main__":
    report(Path(sys.argv[1]))
