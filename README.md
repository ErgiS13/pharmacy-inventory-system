# PharmOS — Hospital Pharmacy Inventory Optimization System

> Algorithmic inventory management for hospital pharmacies using Hash Tables, Min-Heaps, Timsort, and Greedy optimization to eliminate drug shortages and expired medication waste.

---

## What This Does

Hospital pharmacies face two critical risks every day:

1. **Stockouts** — running out of a medication mid-treatment
2. **Waste** — medications expiring before they're used

This system models real pharmacy operations on **10,000 medication records** and solves both problems using classical algorithms. It compares a naive fixed-quantity restocking strategy against a demand-aware greedy algorithm with First-Expired-First-Out (FEFO) dispensing — and shows exactly how much better the algorithmic approach performs.

---

## Algorithms & Data Structures

| Algorithm | Data Structure | Complexity | Purpose |
|-----------|---------------|------------|---------|
| Drug lookup | Hash Table (dict) | **O(1)** avg | Instant drug search by name |
| Expiry tracking | Min-Heap (heapq) | **O(log n)** | FEFO — soonest-expiring first |
| Demand ranking | Timsort | **O(n log n)** | Identify high-priority drugs |
| Greedy reorder | Array scan | **O(n)** | Demand-aware restocking |
| Expired detection | Arithmetic | **O(1)** | `expiry_ns − NOW_NS < 0` |
| k-day simulation | Nested loop | **O(k·n)** | Full operations simulation |

### Expired Drug Detection — Core Algorithm

Expiry dates are stored as **nanosecond epoch timestamps** (nanoseconds since January 1, 1970). A drug is expired if and only if its timestamp minus the current time is **negative**:

```python
NOW_NS  = time.time_ns()          # e.g. 1,777,049,811,018,893,236
DAY_NS  = 86_400 * 1_000_000_000  # nanoseconds per day

# For each drug on each simulated day:
delta_ns = drug["expiry_ns"] - day_ns
if delta_ns < 0:                   # NEGATIVE = EXPIRED
    expired_units += drug["qty"]
    drug["qty"] = 0
```

---

## Real Benchmark Results

Measured on 10,000 medication records — 5 runs averaged per input size.

```
       n    Hash build    Heap build    Sort O(nlogn)    Lookup O(1)    Sim Greedy     Sim Naive
─────────────────────────────────────────────────────────────────────────────────────────────
     100        44.4μs        29.5μs           10.8μs          546ns      566.7μs      679.9μs
     500       133.6μs        50.7μs           53.6μs          350ns      4.565ms      3.470ms
   1,000       318.5μs       126.7μs          131.9μs          430ns      6.487ms      9.534ms
   5,000       1.402ms       2.425ms          839.7μs          359ns     68.073ms     42.230ms
  10,000       2.773ms       4.824ms          3.631ms          481ns    142.408ms     90.479ms
```

**Hash Table O(1) lookup vs O(n) linear scan:**

```
Drug                      Exact O(1)    Linear O(n)    Speedup
────────────────────────────────────────────────────────────
Vancomycin                    8.3 μs       1.345 ms     162.9×
Insulin Glargine              2.3 μs      20.723 ms    8944.0×
Morphine                      2.9 μs       1.644 ms     575.1×
Warfarin                      1.8 μs       1.068 ms     598.6×
Propofol                      1.1 μs       1.460 ms    1292.0×
```

---

## Greedy vs Naive — Simulation Results

**30-day simulation on 10,000 drugs:**

```
Metric                    Greedy + FEFO           Naive      Improvement
────────────────────────────────────────────────────────────────────────
Shortages (units)                39,867      10,085,965          -99.6%
Expired waste (units)           814,783         840,506           -3.1%
Reorder events                   17,475         147,213          -88.1%
```

**90-day simulation on 10,000 drugs:**

```
Metric                    Greedy + FEFO           Naive      Improvement
────────────────────────────────────────────────────────────────────────
Shortages (units)                39,867      40,874,881          -99.9%
Expired waste (units)           816,399         853,588           -4.4%
Reorder events                   46,433         595,027          -92.2%
```

The greedy algorithm reduces shortages by **99.9%** over 90 days by processing high-demand drugs first and reordering before stockout — not after.

---

## Project Structure

```
pharmos/
├── pharmos.py                          # Main system — all algorithms
├── data/
│   └── hospital_pharmacy_inventory.csv # 10,000 medication records
├── outputs/
│   ├── benchmark_results.txt           # Full timed output (proof)
│   ├── simulation_comparison_90days.csv# Day-by-day greedy vs naive
│   └── top20_soonest_expiring.csv      # Min-heap FEFO output
└── README.md
```

---

## Setup & Run

**Requirements:** Python 3.10+ (no external libraries — stdlib only)

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/pharmos.git
cd pharmos

# 2. Run
python pharmos.py
```

That's it. No pip install, no virtual environment, no config files.

**On Anaconda (Windows):**
1. Open Anaconda Navigator → Launch Jupyter Notebook or Spyder
2. Or open Anaconda Prompt and run: `python pharmos.py`

The script will:
- Generate the 10,000-row dataset on first run (saved to `data/`)
- Load it from CSV on subsequent runs
- Run all 8 steps and print timed results
- Save proof output to `outputs/`

---

## Dataset — 10,000 Medication Records

Generated with realistic hospital pharmacy data including:

| Field | Description | Example |
|-------|-------------|---------|
| `drug_id` | Unique identifier | `RX00001` |
| `drug_name` | Full medication name | `Vancomycin 500mg` |
| `category` | Drug class | `Antibiotic` |
| `quantity` | Current stock | `842` |
| `daily_usage` | Avg units dispensed/day | `137` |
| `expiry_ns` | Expiry as nanosecond epoch | `1787690979828794386` |
| `reorder_point` | Reorder trigger threshold | `685` |
| `cost_per_unit` | Unit cost USD | `$24.50` |
| `days_until_expiry` | Negative = expired | `-30` |

**Dataset stats at generation:**
- 503 expired medications (5.0%) — detected via negative nanosecond delta
- 4,595 below reorder point (46.0%)
- $366,762,841 total inventory value

---

## Time Complexity Analysis

```
Operation                  Structure         Best       Avg        Worst
────────────────────────────────────────────────────────────────────────
Drug lookup by name        Hash Table        O(1)       O(1)       O(n)
Heap build (heapify)       Min-Heap          O(n)       O(n)       O(n)
Peek soonest expiry        Min-Heap          O(1)       O(1)       O(1)
Extract soonest expiry     Min-Heap          O(log n)   O(log n)   O(log n)
Demand ranking             Timsort           O(n log n) O(n log n) O(n log n)
Expired detection          Arithmetic        O(1)       O(1)       O(1)
Greedy reorder pass        Array scan        O(n)       O(n)       O(n)
k-day simulation           Loop              O(k·n)     O(k·n)     O(k·n)
```

---

## Authors

**Ergi Sula** — John Jay College of Criminal Justice, CUNY
**Thomas Kamel** — John Jay College of Criminal Justice, CUNY

CSCI 377 — Computer Algorithms · Due May 8, 2026
