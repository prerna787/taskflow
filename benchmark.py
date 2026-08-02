"""
benchmark.py — runs the Section 2 counting wrappers (insertion_sort_count,
binary_search_count, linear_search_count) against synthetic in-memory task
dicts shaped exactly like the app's real task records (title, priority,
due_date), at three sizes: 10, 500, 3000.

We use synthetic in-memory records (same fields/shape the endpoints operate
on) rather than requiring 3000 real seeded DB rows, per the brief's stated
alternative — this keeps the benchmark fast and reproducible while still
exercising the exact engine (algorithms.py) that powers GET /tasks?sort=
and GET /tasks/search.

Usage:
    python3 benchmark.py
Results are also written to benchmark_results.md.
"""
import random
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.algorithms import (  # noqa: E402
    insertion_sort_count,
    binary_search_count,
    linear_search_count,
    PRIORITY_RANK,
)

PRIORITIES = ["low", "medium", "high"]
SIZES = [10, 500, 3000]


def make_records(n):
    records = []
    for i in range(n):
        priority = random.choice(PRIORITIES)
        records.append(
            {
                "id": i,
                "title": f"Task {i:05d}",
                "priority": priority,
                "priority_rank": PRIORITY_RANK[priority],
                "due_date": random.choice([None, "today", "tomorrow", "next friday"]),
            }
        )
    return records


def run_benchmark():
    lines = []
    lines.append("| size | insertion_sort_count (comparisons) | binary_search_count (comparisons, found) | linear_search_count (comparisons, not found) |")
    lines.append("|---|---|---|---|")

    for n in SIZES:
        records = make_records(n)

        # --- insertion_sort_count: sort a copy by priority_rank
        sort_copy = [dict(r) for r in records]
        sort_comparisons = insertion_sort_count(sort_copy, "priority_rank")

        # --- binary_search_count: search the now-sorted-by-title index for a present title
        title_index = [{"id": r["id"], "title": r["title"]} for r in records]
        title_sort_comparisons = insertion_sort_count(title_index, "title")
        target_title = records[n // 2]["title"]  # a title we know exists
        bsearch_result = binary_search_count(title_index, target_title, "title")

        # --- linear_search_count: search the *unsorted* original index for an absent title
        unsorted_index = [{"id": r["id"], "title": r["title"]} for r in records]
        lsearch_result = linear_search_count(unsorted_index, "TITLE_THAT_DOES_NOT_EXIST", "title")

        row = (
            f"| {n} | {sort_comparisons} | "
            f"{bsearch_result['comparison_count']} (index={bsearch_result['index']}) | "
            f"{lsearch_result['comparison_count']} (index={lsearch_result['index']}) |"
        )
        lines.append(row)
        print(row.replace("|", " ").strip())

    output = "\n".join(lines)
    with open(os.path.join(os.path.dirname(__file__), "benchmark_results.md"), "w") as f:
        f.write("# Benchmark results (Section 2)\n\n")
        f.write(output + "\n")
    print("\nSaved to benchmark_results.md")


if __name__ == "__main__":
    random.seed(42)
    run_benchmark()
