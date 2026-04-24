# Changelog

All notable changes to PharmOS are documented here.

---

## [1.2.0] - 2026-04-24

### Added
- Full unit test suite (`tests/test_pharmos.py`) — 57 tests across 7 test classes
- Tests cover: dataset generation, hash table, min-heap, Timsort, simulation, expired detection, integration
- `tests/` folder structure following standard Python project layout
- `docs/` folder with algorithm design documentation
- `CHANGELOG.md` for development history tracking

### Tested
- All 57 unit tests pass (0 failures, 0 errors)
- Verified greedy outperforms naive on shortages over 30-day simulation
- Verified heap property maintained after heapify on 10,000 records
- Verified hash table O(1) lookup is faster than O(n) linear scan

---

## [1.1.0] - 2026-04-24

### Added
- Benchmark suite across 5 input sizes: 100, 500, 1,000, 5,000, 10,000
- Each benchmark averaged over 5 runs for statistical stability
- Output files saved to `outputs/` for reproducibility
- `simulation_comparison_90days.csv` — day-by-day greedy vs naive data
- `top20_soonest_expiring.csv` — FEFO heap output
- `benchmark_results.txt` — full timed proof of execution

### Results
- Hash table O(1) lookup: ~481ns at n=10,000
- Hash table speedup vs linear scan: up to 8,944×
- Min-heap heapify: 4.824ms at n=10,000
- Timsort: 3.631ms at n=10,000
- Greedy simulation reduced shortages by 99.9% vs naive over 90 days

---

## [1.0.0] - 2026-04-24

### Added
- Core system: `pharmos.py` — single-file implementation, zero external dependencies
- Dataset generator: 10,000 realistic hospital pharmacy medication records
- Fields: drug_id, drug_name, category, form, NDC, lot_number, manufacturer,
  quantity, daily_usage, reorder_point, cost_per_unit, expiry_ns, and more

### Data Structures
- **Hash Table** — O(1) drug lookup by name and ID
- **Min-Heap** — O(log n) FEFO (First-Expired-First-Out) expiry tracking
- **Sorted Array** — O(n log n) demand ranking via Python Timsort

### Algorithms
- **Greedy reorder** — demand-aware restocking at reorder threshold
- **Naive reorder** — fixed 100-unit baseline for comparison
- **Expired detection** — nanosecond epoch arithmetic: `expiry_ns − NOW_NS < 0`
- **Day-by-day simulation** — k-day hospital operations model, O(k·n)

### Key Design Decisions
- Zero external dependencies — stdlib only (csv, heapq, math, time, collections)
- Reproducible dataset via `random.seed(42)`
- Deep copy in simulation prevents dataset mutation
- Nanosecond timestamps match real EHR system precision
