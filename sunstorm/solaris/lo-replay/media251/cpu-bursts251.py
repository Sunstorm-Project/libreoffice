#!/usr/bin/env python3
"""Check phase attribution against watch251 counters and locate CPU bursts."""
import argparse
from pathlib import Path


def check(root, report):
    logs = report.read_text().splitlines()
    if logs[0].split()[:8] != "phase first_sample last_sample peak_rss_KiB peak_brk_KiB cpu_ms minor major".split():
        raise ValueError("unexpected phase schema")
    remaining = {app + "-" + mode for app in ("calc", "writer", "draw")
                 for mode in ("open", "reopen")}
    end = 0
    rows = []
    for line in logs[1:]:
        name, *values = line.split()
        first, last, _, _, cpu, minor, major, _, _ = map(int, values)
        app = name.split("-")[0]
        if first == 1:
            if end != len(rows):
                raise ValueError("incomplete previous launch")
            remaining.remove(name)
            launch = app
            folder = "results" if app == "calc" else "warm-" + app
            data = (root / folder / (name + ".txt")).read_text().splitlines()
            if data[0].split() != "epoch rssKiB virtKiB brkKiB userMs sysMs minor major".split():
                raise ValueError(name + " bad watch header")
            rows = [list(map(int, row.split())) for row in data[1:]]
            end = 0
        if first != end + 1 or not first <= last <= len(rows) or app != launch:
            raise ValueError(name + " invalid range")
        end = last
        prev = rows[first - 2][4:] if first > 1 else [0] * 4
        total = [0] * 4
        for i in range(first, last + 1):
            row = rows[i - 1]
            delta = [x - y for x, y in zip(row[4:], prev)]
            if len(row) != 8 or min(delta) < 0:
                raise ValueError(f"{name} sample {i} invalid counters")
            total = [x + y for x, y in zip(total, delta)]
            prev = row[4:]
            u, s, mi, ma = delta
            if i > 1 and (u >= 3000 or (u >= 800 and mi + ma == 0)):
                yield name, i, row[0] - rows[i - 2][0], u, s, mi, ma
        if (sum(total[:2]), *total[2:]) != (cpu, minor, major):
            raise ValueError(name + " report does not match watch counters")
    if remaining or end != len(rows):
        raise ValueError("incomplete phase coverage")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    hits = list(check(args.root, args.report))
    print("phase sample elapsed_s user_ms sys_ms minor major")
    for hit in hits:
        print(*hit)
