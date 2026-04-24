"""
================================================================================
  PharmOS — Hospital Pharmacy Inventory Optimization System
  Authors : Ergi Sula & Thomas Kamel
  Course  : CSCI 377 — Computer Algorithms
  School  : John Jay College of Criminal Justice, CUNY
================================================================================

  Algorithms implemented:
    1. Hash Table  — O(1)       drug lookup by name
    2. Min-Heap    — O(log n)   earliest-expiry-first (FEFO) tracking
    3. Timsort     — O(n log n) demand ranking
    4. Greedy      — O(n)       demand-aware reorder strategy
    5. Naive       — O(n)       fixed-quantity baseline (for comparison)

  Expired detection: expiry_ns - NOW_NS < 0  (negative nanosecond delta)
================================================================================
"""

import csv
import heapq
import math
import os
import random
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────────────
#  CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────
NOW_NS  = time.time_ns()            # current time — nanoseconds since 1/1/1970
DAY_NS  = 86_400 * 1_000_000_000   # nanoseconds in one day
NOW_DT  = datetime.now()

DATASET_PATH = Path(__file__).parent / "data" / "hospital_pharmacy_inventory.csv"
OUTPUT_DIR   = Path(__file__).parent / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

random.seed(42)  # reproducible dataset

# ──────────────────────────────────────────────────────────────────────────────
#  DRUG CATALOG  (realistic hospital formulary)
# ──────────────────────────────────────────────────────────────────────────────
DRUGS = [
    ("Amoxicillin",               "Antibiotic",       (0.15,   2.50)),
    ("Azithromycin",              "Antibiotic",       (0.80,   5.00)),
    ("Ciprofloxacin",             "Antibiotic",       (0.50,   4.00)),
    ("Doxycycline",               "Antibiotic",       (0.20,   1.80)),
    ("Vancomycin",                "Antibiotic",       (8.00,  45.00)),
    ("Meropenem",                 "Antibiotic",       (15.00, 80.00)),
    ("Piperacillin-Tazobactam",   "Antibiotic",       (12.00, 60.00)),
    ("Metronidazole",             "Antibiotic",       (0.30,   3.00)),
    ("Clindamycin",               "Antibiotic",       (1.50,   8.00)),
    ("Trimethoprim-Sulfamethoxazole", "Antibiotic",   (0.25,   2.00)),
    ("Metformin",                 "Antidiabetic",     (0.05,   0.80)),
    ("Insulin Glargine",          "Antidiabetic",     (25.00,120.00)),
    ("Insulin Lispro",            "Antidiabetic",     (22.00,110.00)),
    ("Glipizide",                 "Antidiabetic",     (0.10,   1.20)),
    ("Sitagliptin",               "Antidiabetic",     (8.00,  35.00)),
    ("Empagliflozin",             "Antidiabetic",     (12.00, 50.00)),
    ("Lisinopril",                "Antihypertensive", (0.05,   0.60)),
    ("Amlodipine",                "Antihypertensive", (0.08,   0.90)),
    ("Losartan",                  "Antihypertensive", (0.10,   1.20)),
    ("Metoprolol",                "Antihypertensive", (0.06,   0.70)),
    ("Carvedilol",                "Antihypertensive", (0.15,   1.50)),
    ("Hydralazine",               "Antihypertensive", (0.20,   2.00)),
    ("Atorvastatin",              "Lipid-lowering",   (0.08,   1.00)),
    ("Rosuvastatin",              "Lipid-lowering",   (0.12,   1.50)),
    ("Simvastatin",               "Lipid-lowering",   (0.06,   0.80)),
    ("Omeprazole",                "GI",               (0.10,   1.00)),
    ("Pantoprazole",              "GI",               (0.12,   1.20)),
    ("Ondansetron",               "GI",               (0.50,   4.00)),
    ("Metoclopramide",            "GI",               (0.15,   1.50)),
    ("Famotidine",                "GI",               (0.20,   2.00)),
    ("Morphine",                  "Analgesic",        (1.00,   8.00)),
    ("Oxycodone",                 "Analgesic",        (0.80,   6.00)),
    ("Hydrocodone",               "Analgesic",        (0.60,   5.00)),
    ("Tramadol",                  "Analgesic",        (0.40,   3.50)),
    ("Fentanyl",                  "Analgesic",        (5.00,  30.00)),
    ("Ketorolac",                 "Analgesic",        (0.50,   4.00)),
    ("Ibuprofen",                 "Analgesic",        (0.05,   0.50)),
    ("Acetaminophen",             "Analgesic",        (0.03,   0.40)),
    ("Naloxone",                  "Emergency",        (20.00,150.00)),
    ("Epinephrine",               "Emergency",        (15.00, 80.00)),
    ("Atropine",                  "Emergency",        (5.00,  25.00)),
    ("Adenosine",                 "Emergency",        (10.00, 45.00)),
    ("Amiodarone",                "Cardiac",          (8.00,  40.00)),
    ("Digoxin",                   "Cardiac",          (0.50,   5.00)),
    ("Furosemide",                "Cardiac",          (0.10,   1.20)),
    ("Warfarin",                  "Anticoagulant",    (0.15,   1.50)),
    ("Heparin",                   "Anticoagulant",    (2.00,  15.00)),
    ("Enoxaparin",                "Anticoagulant",    (8.00,  40.00)),
    ("Clopidogrel",               "Anticoagulant",    (0.80,   6.00)),
    ("Apixaban",                  "Anticoagulant",    (10.00, 45.00)),
    ("Levothyroxine",             "Hormone",          (0.10,   1.20)),
    ("Prednisone",                "Steroid",          (0.08,   0.90)),
    ("Methylprednisolone",        "Steroid",          (1.50,  12.00)),
    ("Dexamethasone",             "Steroid",          (0.50,   5.00)),
    ("Albuterol",                 "Pulmonary",        (0.80,   6.00)),
    ("Ipratropium",               "Pulmonary",        (1.20,   8.00)),
    ("Budesonide",                "Pulmonary",        (3.00,  20.00)),
    ("Sertraline",                "Psychiatric",      (0.10,   1.20)),
    ("Escitalopram",              "Psychiatric",      (0.12,   1.50)),
    ("Fluoxetine",                "Psychiatric",      (0.08,   1.00)),
    ("Quetiapine",                "Psychiatric",      (0.50,   5.00)),
    ("Haloperidol",               "Psychiatric",      (0.30,   3.00)),
    ("Lorazepam",                 "CNS",              (0.50,   4.50)),
    ("Diazepam",                  "CNS",              (0.30,   3.00)),
    ("Midazolam",                 "CNS",              (1.00,   8.00)),
    ("Phenytoin",                 "CNS",              (0.40,   3.50)),
    ("Levetiracetam",             "CNS",              (1.50,  10.00)),
    ("Gabapentin",                "CNS",              (0.15,   1.80)),
    ("Propofol",                  "Anesthesia",       (5.00,  25.00)),
    ("Ketamine",                  "Anesthesia",       (3.00,  18.00)),
    ("Succinylcholine",           "Anesthesia",       (4.00,  20.00)),
    ("Methotrexate",              "Oncology",         (10.00, 80.00)),
    ("Doxorubicin",               "Oncology",         (50.00,300.00)),
    ("Paclitaxel",                "Oncology",         (80.00,500.00)),
    ("Acyclovir",                 "Antiviral",        (1.00,   8.00)),
    ("Oseltamivir",               "Antiviral",        (5.00,  30.00)),
    ("Remdesivir",                "Antiviral",        (200.00,1000.00)),
    ("Tacrolimus",                "Immunosuppressant",(15.00, 90.00)),
    ("Mycophenolate",             "Immunosuppressant",(2.00,  15.00)),
    ("Calcium Carbonate",         "Supplement",       (0.02,   0.30)),
    ("Vitamin D3",                "Supplement",       (0.05,   0.60)),
    ("Iron Sulfate",              "Supplement",       (0.03,   0.40)),
    ("Folic Acid",                "Supplement",       (0.02,   0.25)),
    ("Potassium Chloride",        "Electrolyte",      (0.10,   1.20)),
    ("Sodium Bicarbonate",        "Electrolyte",      (0.15,   1.50)),
    ("Magnesium Sulfate",         "Electrolyte",      (0.20,   2.00)),
    ("Normal Saline 0.9%",        "IV Fluid",         (0.80,   5.00)),
    ("Lactated Ringer's",         "IV Fluid",         (1.00,   6.00)),
    ("Dextrose 5%",               "IV Fluid",         (0.90,   5.50)),
    ("Albumin 25%",               "IV Fluid",         (80.00, 400.00)),
    ("Aspirin",                   "Analgesic",        (0.02,   0.30)),
    ("Naproxen",                  "Analgesic",        (0.08,   0.90)),
    ("Celecoxib",                 "Analgesic",        (0.50,   4.00)),
]

STRENGTHS     = ["25mg","50mg","100mg","250mg","500mg","1000mg",
                 "5mg/mL","10mg/mL","40mg","80mg","200mg","400mg"]
FORMS         = ["Tablet","Capsule","Injection","Oral Solution",
                 "IV Bag","Patch","Inhaler","Suspension"]
MANUFACTURERS = ["Pfizer","Johnson & Johnson","Merck","AbbVie",
                 "Bristol-Myers Squibb","Novartis","Roche","Sanofi",
                 "GlaxoSmithKline","AstraZeneca","Eli Lilly","Amgen",
                 "Gilead Sciences","Baxter","Fresenius Kabi",
                 "Hospira","Mylan","Teva","Sandoz","Hikma"]
LOCATIONS     = ["Pharmacy Main","ICU Satellite","ER Satellite",
                 "OR Satellite","Oncology Satellite","Pediatrics Satellite"]


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — DATASET GENERATION
# ══════════════════════════════════════════════════════════════════════════════
def generate_dataset(n: int = 10_000) -> list[dict]:
    """
    Generate n realistic hospital pharmacy medication records.
    Each record contains all fields needed for algorithmic processing.
    """
    records = []
    for i in range(n):
        base_name, category, cost_range = DRUGS[i % len(DRUGS)]
        if i < len(DRUGS):
            full_name = base_name
        else:
            tier      = i // len(DRUGS)
            strength  = STRENGTHS[tier % len(STRENGTHS)]
            full_name = f"{base_name} {strength}"

        daily_usage   = random.randint(2, 250)
        quantity      = random.randint(0, daily_usage * random.randint(3, 45))
        reorder_point = daily_usage * random.randint(3, 14)
        days_offset   = random.randint(-45, 900)   # negative = already expired
        expiry_ns     = NOW_NS + days_offset * DAY_NS
        expiry_date   = NOW_DT + timedelta(days=days_offset)
        cost          = round(random.uniform(*cost_range), 2)
        days_supply   = quantity // daily_usage if daily_usage > 0 else 0

        records.append({
            "drug_id":          f"RX{i+1:05d}",
            "drug_name":        full_name,
            "category":         category,
            "form":             FORMS[i % len(FORMS)],
            "strength":         STRENGTHS[i % len(STRENGTHS)],
            "ndc":              f"{random.randint(10000,99999)}-{random.randint(100,999)}-{random.randint(10,99)}",
            "lot_number":       f"LOT{random.randint(100000,999999)}",
            "manufacturer":     MANUFACTURERS[i % len(MANUFACTURERS)],
            "location":         LOCATIONS[i % len(LOCATIONS)],
            "quantity":         quantity,
            "daily_usage":      daily_usage,
            "reorder_point":    reorder_point,
            "reorder_quantity": daily_usage * 14,
            "cost_per_unit":    cost,
            "total_value":      round(quantity * cost, 2),
            "expiration_date":  expiry_date.strftime("%Y-%m-%d"),
            "expiry_ns":        expiry_ns,          # nanoseconds since epoch
            "days_until_expiry":days_offset,
            "days_of_supply":   days_supply,
            "below_reorder":    quantity <= reorder_point,
            "expired":          days_offset < 0,    # negative delta = expired
        })
    return records


def save_dataset(records: list[dict], path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def load_dataset(path: Path) -> list[dict]:
    records = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            records.append({
                "drug_id":          row["drug_id"],
                "drug_name":        row["drug_name"],
                "category":         row["category"],
                "form":             row["form"],
                "strength":         row["strength"],
                "ndc":              row["ndc"],
                "lot_number":       row["lot_number"],
                "manufacturer":     row["manufacturer"],
                "location":         row["location"],
                "quantity":         int(row["quantity"]),
                "daily_usage":      int(row["daily_usage"]),
                "reorder_point":    int(row["reorder_point"]),
                "reorder_quantity": int(row["reorder_quantity"]),
                "cost_per_unit":    float(row["cost_per_unit"]),
                "total_value":      float(row["total_value"]),
                "expiration_date":  row["expiration_date"],
                "expiry_ns":        int(row["expiry_ns"]),
                "days_until_expiry":int(row["days_until_expiry"]),
                "days_of_supply":   int(row["days_of_supply"]),
                "below_reorder":    row["below_reorder"] == "True",
                "expired":          row["expired"] == "True",
            })
    return records


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — DATA STRUCTURES
# ══════════════════════════════════════════════════════════════════════════════

# ── 2a. Hash Table  O(1) ──────────────────────────────────────────────────────
def build_hash_table(dataset: list[dict]) -> tuple[dict, dict]:
    """
    Hash table: drug name (lowercase) → record.
    Python dict is a hash table. Average O(1) get/set.
    Also builds ID → record table for O(1) ID lookup.

    Time complexity  : O(n) to build
    Lookup complexity: O(1) average, O(n) worst case (hash collision)
    Space complexity : O(n)
    """
    by_name = defaultdict(list)
    by_id   = {}
    for d in dataset:
        by_name[d["drug_name"].lower()].append(d)
        by_id[d["drug_id"]] = d
    return dict(by_name), by_id


def hash_lookup(by_name: dict, by_id: dict,
                query: str, exact: bool = True) -> tuple[list, int, int]:
    """
    Exact lookup  : O(1) — single hash computation + bucket access
    Partial lookup: O(n) — full scan (used only to show speedup difference)

    Returns (results, exact_time_ns, partial_time_ns)
    """
    q = query.lower().strip()

    # O(1) exact
    t0 = time.perf_counter_ns()
    exact_result = by_name.get(q, [])
    t1 = time.perf_counter_ns()
    exact_ns = t1 - t0

    # O(n) partial — for timing comparison only
    t0 = time.perf_counter_ns()
    partial = [v for vals in by_name.values() for v in vals if q in v["drug_name"].lower()]
    t1 = time.perf_counter_ns()
    partial_ns = t1 - t0

    results = exact_result if exact_result else partial
    return results, exact_ns, partial_ns


# ── 2b. Min-Heap  O(log n) ───────────────────────────────────────────────────
def build_min_heap(dataset: list[dict]) -> list:
    """
    Min-heap keyed on expiry_ns (nanoseconds since epoch 1/1/1970).
    Root always = soonest-expiring drug → enables FEFO dispensing policy.

    Expired detection: delta_ns = expiry_ns - NOW_NS
                       delta_ns < 0  →  drug is expired (negative = past)

    heapify  : O(n)
    insert   : O(log n)
    extract  : O(log n)
    peek root: O(1)
    """
    heap = [(d["expiry_ns"], d["drug_id"], d) for d in dataset]
    t0 = time.perf_counter_ns()
    heapq.heapify(heap)
    t1 = time.perf_counter_ns()
    return heap, t1 - t0


def heap_extract_top(heap: list, k: int) -> tuple[list, int]:
    """Extract k soonest-expiring drugs. O(k log n)."""
    heap_copy = heap[:]
    results   = []
    t0 = time.perf_counter_ns()
    for _ in range(min(k, len(heap_copy))):
        expiry_ns, _, drug = heapq.heappop(heap_copy)
        delta_ns = expiry_ns - NOW_NS   # negative = expired
        results.append({**drug, "delta_ns": delta_ns, "is_expired": delta_ns < 0})
    t1 = time.perf_counter_ns()
    return results, t1 - t0


# ── 2c. Sorted Array  O(n log n) ─────────────────────────────────────────────
def build_sorted_demand(dataset: list[dict]) -> tuple[list, int]:
    """
    Sort all drugs by daily_usage descending.
    Python's Timsort: O(n log n) — stable, adaptive, industry standard.
    """
    t0 = time.perf_counter_ns()
    sorted_arr = sorted(dataset, key=lambda d: d["daily_usage"], reverse=True)
    t1 = time.perf_counter_ns()
    return sorted_arr, t1 - t0


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — SIMULATION ALGORITHMS
# ══════════════════════════════════════════════════════════════════════════════
def simulate(dataset: list[dict], days: int,
             strategy: str, buffer: float = 1.5) -> dict:
    """
    Simulate k days of hospital pharmacy operations.

    GREEDY strategy:
      - Process drugs in descending daily_usage order (sorted array)
      - Reorder when qty ≤ reorder_point (proactive, not reactive)
      - Reorder amount = daily_usage × 14 days × buffer factor
      - Consume soonest-expiring stock first (FEFO via heap ordering)
      - Complexity: O(k · n log n) with sorting, O(k · n) per day

    NAIVE strategy:
      - Process drugs in original order (no demand awareness)
      - Reorder only when qty hits exactly 0 (reactive)
      - Reorder fixed 100 units regardless of demand
      - No expiry awareness
      - Complexity: O(k · n)

    Expired detection per drug per day:
      delta_ns = drug["expiry_ns"] - day_ns
      if delta_ns < 0:  ← NEGATIVE = EXPIRED
          expired_units += drug["qty"]
    """
    # Deep copy so we don't mutate the original dataset
    state = [dict(d, qty=d["quantity"]) for d in dataset]

    # Greedy: process highest-demand drugs first
    if strategy == "greedy":
        process_order = sorted(state, key=lambda d: d["daily_usage"], reverse=True)
    else:
        process_order = state

    shortages     = 0
    expired_units = 0
    reorders      = 0
    reorder_cost  = 0.0
    daily_log     = []

    t0 = time.perf_counter_ns()

    for day in range(days):
        day_ns    = NOW_NS + day * DAY_NS
        d_short   = 0
        d_expired = 0
        d_reorder = 0
        d_cost    = 0.0

        for d in process_order:

            # ── Step 1: consume daily usage ──────────────────────────────────
            if d["qty"] >= d["daily_usage"]:
                d["qty"] -= d["daily_usage"]
            else:
                short      = d["daily_usage"] - d["qty"]
                shortages += short
                d_short   += short
                d["qty"]   = 0

            # ── Step 2: expired check via negative nanosecond delta ──────────
            delta_ns = d["expiry_ns"] - day_ns   # core algorithm
            if delta_ns < 0 and d["qty"] > 0:
                expired_units += d["qty"]
                d_expired     += d["qty"]
                d["qty"]       = 0
                d["expiry_ns"] = day_ns + 180 * DAY_NS  # reset expiry on restock

            # ── Step 3: reorder decision ─────────────────────────────────────
            if strategy == "greedy":
                if d["qty"] <= d["reorder_point"]:
                    amt          = int(d["daily_usage"] * 14 * buffer)
                    cost         = amt * d["cost_per_unit"]
                    d["qty"]    += amt
                    d["expiry_ns"] = day_ns + 365 * DAY_NS
                    reorders    += 1
                    reorder_cost += cost
                    d_reorder   += 1
                    d_cost      += cost
            else:  # naive
                if d["qty"] == 0:
                    amt          = 100
                    cost         = amt * d["cost_per_unit"]
                    d["qty"]    += amt
                    reorders    += 1
                    reorder_cost += cost
                    d_reorder   += 1
                    d_cost      += cost

        daily_log.append({
            "day":      day + 1,
            "shortages":d_short,
            "expired":  d_expired,
            "reorders": d_reorder,
            "cost":     round(d_cost, 2),
        })

    t1 = time.perf_counter_ns()

    return {
        "strategy":     strategy,
        "days":         days,
        "buffer":       buffer,
        "shortages":    shortages,
        "expired_units":expired_units,
        "reorders":     reorders,
        "reorder_cost": round(reorder_cost, 2),
        "elapsed_ns":   t1 - t0,
        "elapsed_ms":   round((t1 - t0) / 1e6, 2),
        "daily_log":    daily_log,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 4 — BENCHMARKING  (multiple input sizes)
# ══════════════════════════════════════════════════════════════════════════════
def run_benchmarks(dataset: list[dict]) -> dict:
    """
    Measure algorithm runtimes at multiple input sizes (n).
    Matches the experimental table required for CSCI 377 report.

    Each measurement repeated 5 times; average is recorded.
    """
    sizes   = [100, 500, 1_000, 5_000, 10_000]
    results = {
        "hash_build":    [],
        "heap_build":    [],
        "sort":          [],
        "hash_lookup":   [],
        "heap_extract":  [],
        "sim_greedy_30": [],
        "sim_naive_30":  [],
    }

    print("\n  Running benchmarks across input sizes...")
    print(f"  {'n':>8}  {'Hash build':>12}  {'Heap build':>12}  {'Sort':>12}  {'Lookup O(1)':>14}  {'Heap extract':>14}  {'Greedy sim':>12}  {'Naive sim':>12}")
    print("  " + "─" * 110)

    for n in sizes:
        subset = dataset[:n]
        RUNS   = 5

        # Hash table build
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter_ns()
            build_hash_table(subset)
            times.append(time.perf_counter_ns() - t0)
        hash_build_avg = int(sum(times) / RUNS)

        # Heap build
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter_ns()
            h  = [(d["expiry_ns"], d["drug_id"], d) for d in subset]
            heapq.heapify(h)
            times.append(time.perf_counter_ns() - t0)
        heap_build_avg = int(sum(times) / RUNS)

        # Sort
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter_ns()
            sorted(subset, key=lambda d: d["daily_usage"], reverse=True)
            times.append(time.perf_counter_ns() - t0)
        sort_avg = int(sum(times) / RUNS)

        # Hash lookup O(1)
        by_name, by_id = build_hash_table(subset)
        sample_key     = subset[0]["drug_name"].lower()
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter_ns()
            by_name.get(sample_key)
            times.append(time.perf_counter_ns() - t0)
        lookup_avg = int(sum(times) / RUNS)

        # Heap extract top-10
        heap, _ = build_min_heap(subset)
        times   = []
        for _ in range(RUNS):
            _, elapsed = heap_extract_top(heap, 10)
            times.append(elapsed)
        heap_ext_avg = int(sum(times) / RUNS)

        # Simulation greedy 30 days
        times = []
        for _ in range(RUNS):
            r = simulate(subset, days=30, strategy="greedy")
            times.append(r["elapsed_ns"])
        sim_g_avg = int(sum(times) / RUNS)

        # Simulation naive 30 days
        times = []
        for _ in range(RUNS):
            r = simulate(subset, days=30, strategy="naive")
            times.append(r["elapsed_ns"])
        sim_n_avg = int(sum(times) / RUNS)

        results["hash_build"].append((n, hash_build_avg))
        results["heap_build"].append((n, heap_build_avg))
        results["sort"].append((n, sort_avg))
        results["hash_lookup"].append((n, lookup_avg))
        results["heap_extract"].append((n, heap_ext_avg))
        results["sim_greedy_30"].append((n, sim_g_avg))
        results["sim_naive_30"].append((n, sim_n_avg))

        def fmt(ns): return f"{ns/1e6:.3f}ms" if ns > 1_000_000 else f"{ns/1e3:.1f}μs" if ns > 1_000 else f"{ns}ns"
        print(f"  {n:>8,}  {fmt(hash_build_avg):>12}  {fmt(heap_build_avg):>12}  "
              f"{fmt(sort_avg):>12}  {fmt(lookup_avg):>14}  {fmt(heap_ext_avg):>14}  "
              f"{fmt(sim_g_avg):>12}  {fmt(sim_n_avg):>12}")

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — OUTPUT / REPORTING
# ══════════════════════════════════════════════════════════════════════════════
def sep(char="─", width=80): print(char * width)

def print_header(title: str):
    sep("═")
    print(f"  {title}")
    sep("═")

def save_results_txt(content: str, filename: str):
    path = OUTPUT_DIR / filename
    with open(path, "w") as f:
        f.write(content)
    print(f"  → Saved: {path}")

def format_ns(ns: int) -> str:
    if ns > 1_000_000: return f"{ns/1e6:.3f} ms"
    if ns > 1_000:     return f"{ns/1e3:.1f} μs"
    return f"{ns} ns"


# ══════════════════════════════════════════════════════════════════════════════
#  SECTION 6 — MAIN
# ══════════════════════════════════════════════════════════════════════════════
def main():
    output_lines = []  # collect all output to save as proof

    def log(line=""):
        print(line)
        output_lines.append(line)

    # ── HEADER ────────────────────────────────────────────────────────────────
    log("=" * 80)
    log("  PharmOS — Hospital Pharmacy Inventory Optimization System")
    log("  Authors : Ergi Sula & Thomas Kamel")
    log("  CSCI 377 — John Jay College of Criminal Justice, CUNY")
    log("=" * 80)
    log(f"  Run timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"  NOW_NS        : {NOW_NS:,}  (nanoseconds since epoch 1/1/1970)")
    log()

    # ── STEP 1: DATASET ───────────────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 1 — DATASET GENERATION")
    log("─" * 80)

    if DATASET_PATH.exists():
        log(f"  Loading existing dataset from {DATASET_PATH} ...")
        t0      = time.perf_counter_ns()
        dataset = load_dataset(DATASET_PATH)
        elapsed = time.perf_counter_ns() - t0
        log(f"  Loaded  {len(dataset):,} records in {format_ns(elapsed)}")
    else:
        log("  Generating 10,000 medication records...")
        t0      = time.perf_counter_ns()
        dataset = generate_dataset(10_000)
        elapsed = time.perf_counter_ns() - t0
        log(f"  Generated {len(dataset):,} records in {format_ns(elapsed)}")
        save_dataset(dataset, DATASET_PATH)
        log(f"  Saved to {DATASET_PATH}")

    expired       = sum(1 for d in dataset if d["expired"])
    below_reorder = sum(1 for d in dataset if d["below_reorder"])
    total_value   = sum(d["total_value"] for d in dataset)
    log()
    log(f"  Total records      : {len(dataset):,}")
    log(f"  Expired (neg delta): {expired:,}   ({expired/len(dataset)*100:.1f}%)")
    log(f"  Below reorder pt   : {below_reorder:,}   ({below_reorder/len(dataset)*100:.1f}%)")
    log(f"  Total inv. value   : ${total_value:,.2f}")
    log()

    # ── STEP 2: BUILD DATA STRUCTURES ─────────────────────────────────────────
    log("─" * 80)
    log("  STEP 2 — BUILDING DATA STRUCTURES")
    log("─" * 80)

    # Hash table
    t0 = time.perf_counter_ns()
    by_name, by_id = build_hash_table(dataset)
    ht_time = time.perf_counter_ns() - t0
    log(f"  [Hash Table]  Built {len(by_name):,} name buckets in {format_ns(ht_time)}  → O(n)")

    # Min-heap
    heap, heap_time = build_min_heap(dataset)
    log(f"  [Min-Heap]    Heapified {len(heap):,} records in {format_ns(heap_time)}  → O(n)")
    root_drug = heap[0][2]
    root_days = heap[0][2]["days_until_expiry"]
    log(f"  [Min-Heap]    Root = '{root_drug['drug_name']}' "
        f"({'EXPIRED ' + str(abs(root_days)) + 'd ago' if root_days < 0 else str(root_days) + 'd until expiry'})")

    # Sorted demand array
    sorted_demand, sort_time = build_sorted_demand(dataset)
    log(f"  [Timsort]     Sorted {len(sorted_demand):,} records in {format_ns(sort_time)}  → O(n log n)")
    log(f"  [Timsort]     Top drug = '{sorted_demand[0]['drug_name']}' "
        f"({sorted_demand[0]['daily_usage']} units/day)")
    log()

    # ── STEP 3: HASH TABLE DEMO ───────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 3 — HASH TABLE LOOKUP  [O(1) vs O(n) comparison]")
    log("─" * 80)

    demo_drugs = ["Vancomycin", "Insulin Glargine", "Morphine", "Warfarin", "Propofol"]
    log(f"  {'Drug':<30}  {'Exact O(1)':>14}  {'Linear O(n)':>14}  {'Speedup':>10}  {'Result'}")
    log("  " + "─" * 78)
    for drug in demo_drugs:
        results, exact_ns, partial_ns = hash_lookup(by_name, by_id, drug)
        speedup = round(partial_ns / max(exact_ns, 1), 1)
        found   = f"Found {len(results)} record(s)" if results else "Not found"
        log(f"  {drug:<30}  {format_ns(exact_ns):>14}  {format_ns(partial_ns):>14}  "
            f"{speedup:>9.1f}×  {found}")
    log()

    # ── STEP 4: MIN-HEAP FEFO DEMO ────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 4 — MIN-HEAP EXPIRY TRACKING  [FEFO — First Expired First Out]")
    log("─" * 80)
    log("  Expired detection: delta_ns = expiry_ns − NOW_NS  →  negative = expired")
    log()

    top20, heap_time = heap_extract_top(heap, 20)
    n = len(dataset)
    log(f"  Extracted top 20 soonest-expiring drugs in {format_ns(heap_time)}")
    log(f"  O(k log n) = O(20 × log({n:,})) ≈ O(20 × {math.log2(n):.1f}) = {20 * math.log2(n):.0f} ops")
    log()
    log(f"  {'#':<4}  {'Drug':<35}  {'Qty':>6}  {'Expiry date':>12}  {'Delta ns':>22}  {'Status'}")
    log("  " + "─" * 100)
    for i, d in enumerate(top20, 1):
        status = (f"EXPIRED {abs(d['days_until_expiry'])}d ago"
                  if d["is_expired"] else f"Expires in {d['days_until_expiry']}d")
        log(f"  {i:<4}  {d['drug_name']:<35}  {d['quantity']:>6}  "
            f"{d['expiration_date']:>12}  {d['delta_ns']:>22,}  {status}")
    log()

    # ── STEP 5: DEMAND RANKING ────────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 5 — DEMAND RANKING  [Timsort O(n log n)]")
    log("─" * 80)
    log(f"  n = {n:,},  log₂(n) = {math.log2(n):.2f},  n·log₂(n) ≈ {n*math.log2(n):,.0f} ops")
    log()
    log(f"  {'Rank':<6}  {'Drug':<35}  {'Usage/day':>10}  {'Qty':>8}  {'Days supply':>12}  {'Stock status'}")
    log("  " + "─" * 90)
    for i, d in enumerate(sorted_demand[:15], 1):
        status = "REORDER NOW" if d["below_reorder"] else "OK"
        log(f"  {i:<6}  {d['drug_name']:<35}  {d['daily_usage']:>10}  "
            f"{d['quantity']:>8}  {d['days_of_supply']:>12}  {status}")
    log()

    # ── STEP 6: SIMULATION ────────────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 6 — SIMULATION  [Greedy vs Naive — 30 days & 90 days]")
    log("─" * 80)

    for days in [30, 90]:
        log(f"\n  ── {days}-DAY SIMULATION ──")
        greedy = simulate(dataset, days=days, strategy="greedy", buffer=1.5)
        naive  = simulate(dataset, days=days, strategy="naive")

        log(f"\n  {'Metric':<25}  {'Greedy + FEFO':>18}  {'Naive':>18}  {'Improvement':>14}")
        log("  " + "─" * 80)

        def pct(g, n):
            if n == 0: return "—"
            return f"{(g-n)/n*100:+.1f}%"

        log(f"  {'Shortages (units)':<25}  {greedy['shortages']:>18,}  {naive['shortages']:>18,}  {pct(greedy['shortages'], naive['shortages']):>14}")
        log(f"  {'Expired waste (units)':<25}  {greedy['expired_units']:>18,}  {naive['expired_units']:>18,}  {pct(greedy['expired_units'], naive['expired_units']):>14}")
        log(f"  {'Reorder events':<25}  {greedy['reorders']:>18,}  {naive['reorders']:>18,}  {pct(greedy['reorders'], naive['reorders']):>14}")
        log(f"  {'Reorder cost ($)':<25}  ${greedy['reorder_cost']:>17,.2f}  ${naive['reorder_cost']:>17,.2f}  {pct(greedy['reorder_cost'], naive['reorder_cost']):>14}")
        log(f"  {'Simulation time':<25}  {format_ns(greedy['elapsed_ns']):>18}  {format_ns(naive['elapsed_ns']):>18}")
        log(f"  {'Complexity':<25}  {'O(k·n)'!s:>18}  {'O(k·n)'!s:>18}")

    log()

    # ── STEP 7: BENCHMARKS ────────────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 7 — BENCHMARKS  (5 runs averaged per size)")
    log("─" * 80)

    bench = run_benchmarks(dataset)

    log()
    log("  BENCHMARK SUMMARY TABLE")
    log(f"  {'n':>8}  {'Hash build':>14}  {'Heap build':>14}  {'Sort O(nlogn)':>16}  {'Lookup O(1)':>14}  {'Sim Greedy':>12}  {'Sim Naive':>12}")
    log("  " + "─" * 100)
    for i in range(len(bench["hash_build"])):
        n_val = bench["hash_build"][i][0]
        log(f"  {n_val:>8,}  "
            f"{format_ns(bench['hash_build'][i][1]):>14}  "
            f"{format_ns(bench['heap_build'][i][1]):>14}  "
            f"{format_ns(bench['sort'][i][1]):>16}  "
            f"{format_ns(bench['hash_lookup'][i][1]):>14}  "
            f"{format_ns(bench['sim_greedy_30'][i][1]):>12}  "
            f"{format_ns(bench['sim_naive_30'][i][1]):>12}")
    log()

    # ── STEP 8: COMPLEXITY SUMMARY ────────────────────────────────────────────
    log("─" * 80)
    log("  STEP 8 — TIME COMPLEXITY SUMMARY")
    log("─" * 80)
    log()
    log(f"  {'Operation':<30}  {'Structure':<20}  {'Best':>10}  {'Average':>10}  {'Worst':>10}")
    log("  " + "─" * 88)
    rows = [
        ("Drug lookup by name",    "Hash Table",   "O(1)",      "O(1)",      "O(n)"),
        ("Heap build (heapify)",   "Min-Heap",     "O(n)",      "O(n)",      "O(n)"),
        ("Peek soonest expiry",    "Min-Heap",     "O(1)",      "O(1)",      "O(1)"),
        ("Extract soonest expiry", "Min-Heap",     "O(log n)",  "O(log n)",  "O(log n)"),
        ("Demand ranking",         "Array/Timsort","O(n log n)","O(n log n)","O(n log n)"),
        ("Expired detection",      "Arithmetic",   "O(1)",      "O(1)",      "O(1)"),
        ("Greedy reorder pass",    "Array scan",   "O(n)",      "O(n)",      "O(n)"),
        ("k-day simulation",       "Loop",         "O(k·n)",    "O(k·n)",    "O(k·n)"),
    ]
    for op, struct, best, avg, worst in rows:
        log(f"  {op:<30}  {struct:<20}  {best:>10}  {avg:>10}  {worst:>10}")
    log()
    log("=" * 80)
    log("  All steps complete.")
    log("=" * 80)

    # ── SAVE PROOF OUTPUT ─────────────────────────────────────────────────────
    full_output = "\n".join(output_lines)
    save_results_txt(full_output, "benchmark_results.txt")

    # Save simulation CSV for GitHub evidence
    greedy_final = simulate(dataset, days=90, strategy="greedy", buffer=1.5)
    naive_final  = simulate(dataset, days=90, strategy="naive")
    sim_csv_path = OUTPUT_DIR / "simulation_comparison_90days.csv"
    with open(sim_csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["day","greedy_shortages","naive_shortages",
                                               "greedy_expired","naive_expired",
                                               "greedy_reorders","naive_reorders",
                                               "greedy_cost","naive_cost"])
        writer.writeheader()
        for i in range(90):
            g = greedy_final["daily_log"][i]
            n = naive_final["daily_log"][i]
            writer.writerow({
                "day":               i + 1,
                "greedy_shortages":  g["shortages"],
                "naive_shortages":   n["shortages"],
                "greedy_expired":    g["expired"],
                "naive_expired":     n["expired"],
                "greedy_reorders":   g["reorders"],
                "naive_reorders":    n["reorders"],
                "greedy_cost":       g["cost"],
                "naive_cost":        n["cost"],
            })
    print(f"  → Saved: {sim_csv_path}")

    # Save top 20 expiring drugs as CSV
    top20_path = OUTPUT_DIR / "top20_soonest_expiring.csv"
    with open(top20_path, "w", newline="") as f:
        if top20:
            writer = csv.DictWriter(f, fieldnames=top20[0].keys())
            writer.writeheader()
            writer.writerows(top20)
    print(f"  → Saved: {top20_path}")

    print(f"\n  All outputs saved to: {OUTPUT_DIR}/")
    print(f"  Files ready for GitHub commit.\n")


if __name__ == "__main__":
    main()
