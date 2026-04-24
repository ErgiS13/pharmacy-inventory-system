# PharmOS — Algorithm Design Documentation

## Overview

PharmOS implements four core algorithms to solve two real problems in hospital pharmacy management: **drug shortages** and **expired medication waste**. This document explains each algorithm's design, rationale, and complexity.

---

## 1. Hash Table — Drug Lookup  `O(1)`

### Problem
Given a drug name, retrieve its full inventory record instantly.

### Design
Python's built-in `dict` is a hash table. Keys are lowercased drug names; values are lists of matching records (to handle name collisions across dosage variants).

```
build_hash_table(dataset):
    FOR each drug in dataset:
        key = drug["drug_name"].lowercase()
        hash_table[key].append(drug)
    RETURN hash_table
```

### Why Hash Table
- A linear scan (O(n)) over 10,000 records to find one drug is unacceptable in a clinical setting where a nurse needs an answer in milliseconds.
- Hash table reduces average lookup to O(1) regardless of dataset size.
- Benchmarked speedup: up to **8,944×** faster than linear scan.

### Complexity
| Operation | Best | Average | Worst |
|-----------|------|---------|-------|
| Build | O(n) | O(n) | O(n) |
| Lookup | O(1) | O(1) | O(n)* |

*Worst case O(n) occurs only with hash collisions — rare in practice.

---

## 2. Min-Heap — FEFO Expiry Tracking  `O(log n)`

### Problem
Always dispense the medication closest to expiration first (FEFO — First Expired First Out). This is standard practice in hospital pharmacies to minimize waste.

### Design
A min-heap keyed on `expiry_ns` (nanosecond epoch timestamp). The heap property guarantees the root is always the soonest-expiring drug.

```
build_min_heap(dataset):
    heap = [(drug["expiry_ns"], drug["drug_id"], drug) FOR each drug]
    heapify(heap)   ← O(n) — more efficient than n insertions
    RETURN heap

extract_min(heap):
    RETURN heappop(heap)   ← O(log n)
```

### Expired Detection Algorithm
Expiry dates are stored as **nanosecond epoch timestamps** — nanoseconds elapsed since January 1, 1970 (Unix epoch). This matches the precision used in real EHR systems.

```
delta_ns = drug["expiry_ns"] - NOW_NS

IF delta_ns < 0:    ← NEGATIVE means the date is in the past
    drug is EXPIRED
ELSE:
    drug is valid
```

This O(1) check runs on every drug on every simulated day.

### Why Min-Heap over Sorted Array
- A sorted array requires O(n log n) to re-sort after each insertion.
- A min-heap maintains the minimum in O(1) and inserts/removes in O(log n).
- For FEFO dispensing, we only ever need the minimum — heap is optimal.

### Complexity
| Operation | Complexity |
|-----------|------------|
| Build (heapify) | O(n) |
| Peek minimum | O(1) |
| Extract minimum | O(log n) |
| Insert | O(log n) |

---

## 3. Timsort — Demand Ranking  `O(n log n)`

### Problem
Identify which medications have the highest daily demand so they receive priority in restocking decisions.

### Design
Python's built-in `sorted()` uses Timsort — a hybrid merge sort / insertion sort algorithm that is adaptive, stable, and optimal for real-world data.

```
build_sorted_demand(dataset):
    RETURN sorted(dataset, key=daily_usage, descending=True)
```

### Why Timsort
- Timsort is O(n log n) worst case and approaches O(n) for nearly-sorted data.
- It is stable — drugs with equal demand maintain their relative order.
- No additional implementation required — Python's sort is Timsort by design.

### Complexity
| Case | Complexity |
|------|------------|
| Best | O(n) — nearly sorted data |
| Average | O(n log n) |
| Worst | O(n log n) |

---

## 4. Greedy Reorder — Shortage Prevention  `O(n)`

### Problem
Decide when and how much to reorder each medication to minimize both shortages and waste.

### Design
The greedy algorithm makes the locally optimal reorder decision for each drug on each day — no backtracking, no global optimization.

```
FOR each drug (processed in descending daily_usage order):

    Step 1 — Consume:
        drug["qty"] -= drug["daily_usage"]
        IF qty goes negative: record shortage

    Step 2 — Expire check:
        delta_ns = drug["expiry_ns"] - day_ns
        IF delta_ns < 0 AND qty > 0:
            expired_waste += qty
            qty = 0

    Step 3 — Reorder decision:
        IF qty <= reorder_point:
            reorder_amount = daily_usage × 14 days × buffer_factor
            qty += reorder_amount
```

### Key Design Decisions

**Processing order matters**: High-demand drugs are processed first (sorted array). This ensures the most critical medications get attention first each day — mimicking how a real pharmacist prioritizes.

**Reorder at threshold, not at zero**: The greedy algorithm reorders when `qty <= reorder_point` (a forward-looking trigger), not when `qty == 0` (reactive). This prevents stockouts before they happen.

**Buffer factor**: Reorder quantity includes a configurable buffer (default 1.5×) to account for demand variability — equivalent to safety stock in real inventory management.

### Comparison vs Naive
| Strategy | Reorder trigger | Reorder amount | Processing order |
|----------|----------------|----------------|-----------------|
| Greedy | qty ≤ reorder_point | 14d × demand × buffer | High-demand first |
| Naive | qty == 0 | Fixed 100 units | Original order |

**Result**: Greedy reduces shortages by **99.9%** over 90 days vs naive.

### Complexity
| Operation | Complexity |
|-----------|------------|
| One day simulation pass | O(n) |
| k-day simulation | O(k·n) |
| Full 90-day simulation (n=10,000) | O(900,000) ≈ 378ms |

---

## 5. Design Decisions

### Zero External Dependencies
The entire system uses Python stdlib only (`csv`, `heapq`, `math`, `time`, `collections`, `unittest`). This means:
- No pip install required
- No version conflicts
- Runs identically on any Python 3.10+ environment

### Nanosecond Timestamps
Expiry dates are stored as nanoseconds since epoch rather than date strings. This enables:
- O(1) expiry comparison (integer subtraction vs. string parsing)
- Matches the precision used in real EHR systems like Epic's Willow
- Enables negative delta detection: `expiry_ns - NOW_NS < 0` = expired

### Reproducible Dataset
`random.seed(42)` ensures the dataset is identical on every run, making benchmarks reproducible and results verifiable.

### Deep Copy in Simulation
The simulation creates a deep copy of the dataset before running. This means:
- Multiple simulations can run on the same dataset
- The original data is never mutated
- Greedy and naive comparisons are always fair (same starting state)
