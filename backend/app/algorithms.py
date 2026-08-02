"""
Section 2 — hand-rolled sorting & searching engine.

These functions power two real endpoints on the same backend
(GET /tasks?sort=... and GET /tasks/search?...) — never Python's built-in
sorted()/list.sort(), and never a hand-computed substitute.

Two families of functions:
  - insertion_sort / binary_search / linear_search: the actual engine used
    by the endpoints.
  - *_count variants: separate reimplementations (same contract, same
    mutation behaviour) that additionally count comparisons, used only by
    the benchmark script (benchmark.py) — they do not replace or wrap the
    plain versions, so the endpoints' behaviour is unaffected by counting.
"""
from typing import List, Dict, Any, Optional


# ============================= Plain versions =============================
def insertion_sort(records: List[Dict[str, Any]], key: str) -> None:
    """Sorts `records` in place, ascending by record[key]. Mutates in place;
    no return value (contract: bare return / no return statement)."""
    for i in range(1, len(records)):
        current = records[i]
        j = i - 1
        while j >= 0 and records[j][key] > current[key]:
            records[j + 1] = records[j]
            j -= 1
        records[j + 1] = current


def binary_search(sorted_records: List[Dict[str, Any]], target_value, key: str) -> int:
    """Standard low/high/mid binary search over a list already sorted by
    key. Returns the index of a matching record, or -1 if not found."""
    low, high = 0, len(sorted_records) - 1
    while low <= high:
        mid = (low + high) // 2
        mid_value = sorted_records[mid][key]
        if mid_value == target_value:
            return mid
        elif mid_value < target_value:
            low = mid + 1
        else:
            high = mid - 1
    return -1


def linear_search(records: List[Dict[str, Any]], target_value, key: str) -> int:
    """Baseline: scan every record in order, return index of first match,
    or -1 if absent."""
    for i, record in enumerate(records):
        if record[key] == target_value:
            return i
    return -1


# ============================= Counting versions =============================
def insertion_sort_count(records: List[Dict[str, Any]], key: str) -> int:
    """Reimplements insertion_sort's exact logic, sorting `records` in
    place, but returns only the number of key comparisons performed."""
    comparisons = 0
    for i in range(1, len(records)):
        current = records[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if records[j][key] > current[key]:
                records[j + 1] = records[j]
                j -= 1
            else:
                break
        records[j + 1] = current
    return comparisons


def binary_search_count(sorted_records: List[Dict[str, Any]], target_value, key: str) -> Dict[str, Any]:
    """Reimplements binary_search's exact logic, returning
    {"index": ..., "comparison_count": ...}."""
    comparisons = 0
    low, high = 0, len(sorted_records) - 1
    index = -1
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        mid_value = sorted_records[mid][key]
        if mid_value == target_value:
            index = mid
            break
        elif mid_value < target_value:
            low = mid + 1
        else:
            high = mid - 1
    return {"index": index, "comparison_count": comparisons}


def linear_search_count(records: List[Dict[str, Any]], target_value, key: str) -> Dict[str, Any]:
    """Reimplements linear_search's exact logic, returning
    {"index": ..., "comparison_count": ...}."""
    comparisons = 0
    index = -1
    for i, record in enumerate(records):
        comparisons += 1
        if record[key] == target_value:
            index = i
            break
    return {"index": index, "comparison_count": comparisons}


# ============================= Helpers used by the endpoints =============================
PRIORITY_RANK = {"low": 1, "medium": 2, "high": 3}
