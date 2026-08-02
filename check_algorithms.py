"""
check_algorithms.py — plain if/else PASS/FAIL checks for Section 2's
algorithms engine (no assert/pytest/unittest).

Run:
    python3 check_algorithms.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.algorithms import (  # noqa: E402
    insertion_sort,
    binary_search,
    linear_search,
    insertion_sort_count,
    binary_search_count,
    linear_search_count,
)


def check(case_name, result, expected):
    if result == expected:
        print(f"PASS: {case_name}")
    else:
        print(f"FAIL: {case_name} — expected {expected}, got {result}")


def run_checks():
    # 1. insertion_sort on an empty list leaves it empty, no error.
    records = []
    insertion_sort(records, "key")
    check("insertion_sort empty list stays empty", records, [])

    # 2. insertion_sort on a single-element list leaves it unchanged.
    records = [{"key": 42}]
    insertion_sort(records, "key")
    check("insertion_sort single-element list unchanged", records, [{"key": 42}])

    # 3. binary_search finds a value at first / last / middle index.
    sorted_records = [{"key": v} for v in [1, 2, 3, 4, 5]]
    check("binary_search finds first index", binary_search(sorted_records, 1, "key"), 0)
    check("binary_search finds last index", binary_search(sorted_records, 5, "key"), 4)
    check("binary_search finds middle index", binary_search(sorted_records, 3, "key"), 2)

    # 4. binary_search returns not-found (-1) when target absent.
    check("binary_search not-found returns -1", binary_search(sorted_records, 99, "key"), -1)

    # 5. insertion_sort_count: sorts correctly (a) and returns plain int > 0 (b).
    unsorted = [{"key": 3}, {"key": 1}, {"key": 2}]
    count = insertion_sort_count(unsorted, "key")
    check("insertion_sort_count sorts correctly", unsorted, [{"key": 1}, {"key": 2}, {"key": 3}])
    is_valid_count = isinstance(count, int) and count > 0
    check("insertion_sort_count returns int > 0", is_valid_count, True)

    # 6. binary_search_count on a sorted list: correct index + comparison_count int > 0.
    sorted_records2 = [{"key": v} for v in [10, 20, 30, 40, 50]]
    result = binary_search_count(sorted_records2, 30, "key")
    index_ok = result["index"] == 2
    count_ok = isinstance(result["comparison_count"], int) and result["comparison_count"] > 0
    check("binary_search_count index correct", index_ok, True)
    check("binary_search_count comparison_count is int > 0", count_ok, True)

    # 7. linear_search_count on an absent value: index == -1, comparison_count == len(list).
    records3 = [{"key": v} for v in [5, 6, 7, 8]]
    result2 = linear_search_count(records3, 999, "key")
    check("linear_search_count not-found index", result2["index"], -1)
    check("linear_search_count comparison_count == list length", result2["comparison_count"], len(records3))


if __name__ == "__main__":
    run_checks()
