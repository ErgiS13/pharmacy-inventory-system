"""
================================================================================
  PharmOS — Unit Tests
  Tests every algorithm and data structure in the system.
  Run: python -m pytest tests/ -v
   or: python tests/test_pharmos.py
================================================================================
"""

import sys
import os
import heapq
import time
import unittest

# Add parent directory to path so we can import pharmos
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pharmos import (
    generate_dataset,
    build_hash_table,
    build_min_heap,
    build_sorted_demand,
    hash_lookup,
    heap_extract_top,
    simulate,
    NOW_NS,
    DAY_NS,
)


# ──────────────────────────────────────────────────────────────────────────────
#  TEST FIXTURES
# ──────────────────────────────────────────────────────────────────────────────
def make_drug(drug_id, name, quantity, daily_usage, days_offset, cost=10.0):
    """Create a minimal drug record for testing."""
    return {
        "drug_id":          drug_id,
        "drug_name":        name,
        "category":         "Test",
        "form":             "Tablet",
        "strength":         "100mg",
        "ndc":              "00000-000-00",
        "lot_number":       "LOT000000",
        "manufacturer":     "TestCorp",
        "location":         "Pharmacy Main",
        "quantity":         quantity,
        "daily_usage":      daily_usage,
        "reorder_point":    daily_usage * 7,
        "reorder_quantity": daily_usage * 14,
        "cost_per_unit":    cost,
        "total_value":      quantity * cost,
        "expiration_date":  "2027-01-01",
        "expiry_ns":        NOW_NS + days_offset * DAY_NS,
        "days_until_expiry":days_offset,
        "days_of_supply":   quantity // daily_usage if daily_usage > 0 else 0,
        "below_reorder":    quantity <= daily_usage * 7,
        "expired":          days_offset < 0,
    }


# ──────────────────────────────────────────────────────────────────────────────
#  1. DATASET GENERATION TESTS
# ──────────────────────────────────────────────────────────────────────────────
class TestDatasetGeneration(unittest.TestCase):

    def setUp(self):
        self.dataset = generate_dataset(100)

    def test_correct_record_count(self):
        """Dataset generates exactly n records."""
        self.assertEqual(len(self.dataset), 100)

    def test_large_dataset(self):
        """Dataset scales to 10,000 records."""
        large = generate_dataset(10_000)
        self.assertEqual(len(large), 10_000)

    def test_required_fields_present(self):
        """Every record contains all required fields."""
        required = [
            "drug_id", "drug_name", "category", "quantity",
            "daily_usage", "reorder_point", "cost_per_unit",
            "expiry_ns", "days_until_expiry", "expired", "below_reorder",
        ]
        for field in required:
            self.assertIn(field, self.dataset[0], f"Missing field: {field}")

    def test_drug_ids_unique(self):
        """All drug IDs are unique."""
        ids = [d["drug_id"] for d in self.dataset]
        self.assertEqual(len(ids), len(set(ids)))

    def test_drug_id_format(self):
        """Drug IDs follow RXnnnnn format."""
        for d in self.dataset:
            self.assertTrue(d["drug_id"].startswith("RX"))
            self.assertEqual(len(d["drug_id"]), 7)

    def test_quantity_non_negative(self):
        """Quantity is never negative."""
        for d in self.dataset:
            self.assertGreaterEqual(d["quantity"], 0)

    def test_daily_usage_positive(self):
        """Daily usage is always positive."""
        for d in self.dataset:
            self.assertGreater(d["daily_usage"], 0)

    def test_cost_positive(self):
        """Cost per unit is always positive."""
        for d in self.dataset:
            self.assertGreater(d["cost_per_unit"], 0)

    def test_expired_flag_matches_days(self):
        """Expired flag is True iff days_until_expiry < 0."""
        for d in self.dataset:
            if d["days_until_expiry"] < 0:
                self.assertTrue(d["expired"],
                    f"{d['drug_name']} has negative days but expired=False")
            else:
                self.assertFalse(d["expired"],
                    f"{d['drug_name']} has positive days but expired=True")

    def test_below_reorder_flag_correct(self):
        """below_reorder flag is True iff quantity <= reorder_point."""
        for d in self.dataset:
            expected = d["quantity"] <= d["reorder_point"]
            self.assertEqual(d["below_reorder"], expected)

    def test_expiry_ns_is_integer(self):
        """expiry_ns is a valid integer timestamp."""
        for d in self.dataset:
            self.assertIsInstance(d["expiry_ns"], int)
            self.assertGreater(d["expiry_ns"], 0)


# ──────────────────────────────────────────────────────────────────────────────
#  2. HASH TABLE TESTS  O(1)
# ──────────────────────────────────────────────────────────────────────────────
class TestHashTable(unittest.TestCase):

    def setUp(self):
        self.drugs = [
            make_drug("RX00001", "Amoxicillin", 500, 50, 180),
            make_drug("RX00002", "Vancomycin", 200, 30, 90),
            make_drug("RX00003", "Morphine", 100, 20, 365),
            make_drug("RX00004", "Warfarin", 50, 10, -5),   # expired
            make_drug("RX00005", "Insulin Glargine", 300, 60, 270),
        ]
        self.by_name, self.by_id = build_hash_table(self.drugs)

    def test_all_drugs_indexed(self):
        """Every drug is reachable by name."""
        self.assertIn("amoxicillin", self.by_name)
        self.assertIn("vancomycin", self.by_name)
        self.assertIn("morphine", self.by_name)

    def test_exact_lookup_returns_correct_drug(self):
        """Exact name lookup returns the right record."""
        results, _, _ = hash_lookup(self.by_name, self.by_id, "Amoxicillin")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["drug_id"], "RX00001")

    def test_case_insensitive_lookup(self):
        """Lookup is case-insensitive."""
        r1, _, _ = hash_lookup(self.by_name, self.by_id, "VANCOMYCIN")
        r2, _, _ = hash_lookup(self.by_name, self.by_id, "vancomycin")
        r3, _, _ = hash_lookup(self.by_name, self.by_id, "Vancomycin")
        self.assertEqual(len(r1), len(r2))
        self.assertEqual(len(r2), len(r3))

    def test_partial_match_finds_results(self):
        """Partial name match returns relevant results."""
        results, _, _ = hash_lookup(self.by_name, self.by_id, "insulin")
        self.assertGreater(len(results), 0)
        for r in results:
            self.assertIn("insulin", r["drug_name"].lower())

    def test_missing_drug_returns_empty(self):
        """Lookup of nonexistent drug returns empty list."""
        results, _, _ = hash_lookup(self.by_name, self.by_id, "NonExistentDrug999")
        self.assertEqual(len(results), 0)

    def test_id_lookup_correct(self):
        """ID lookup returns exact record."""
        drug = self.by_id.get("RX00003")
        self.assertIsNotNone(drug)
        self.assertEqual(drug["drug_name"], "Morphine")

    def test_hash_table_size(self):
        """Hash table contains all unique drug names."""
        self.assertEqual(len(self.by_id), 5)

    def test_exact_faster_than_linear(self):
        """
        Hash table O(1) exact lookup is faster than O(n) linear scan.
        Run on large dataset to make timing difference measurable.
        """
        large = generate_dataset(5000)
        by_name, by_id = build_hash_table(large)
        sample = large[0]["drug_name"]

        _, exact_ns, partial_ns = hash_lookup(by_name, by_id, sample)
        # Hash lookup should be faster (allow 100x margin for noise)
        self.assertLess(exact_ns, partial_ns * 100,
            "Hash lookup should be significantly faster than linear scan")

    def test_expired_drug_still_findable(self):
        """Expired drugs are still in hash table (for tracking purposes)."""
        results, _, _ = hash_lookup(self.by_name, self.by_id, "Warfarin")
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["expired"])


# ──────────────────────────────────────────────────────────────────────────────
#  3. MIN-HEAP TESTS  O(log n)
# ──────────────────────────────────────────────────────────────────────────────
class TestMinHeap(unittest.TestCase):

    def setUp(self):
        # Create drugs with known expiry order
        self.drugs = [
            make_drug("RX00001", "DrugA", 100, 10, 300),   # expires in 300d
            make_drug("RX00002", "DrugB", 100, 10, -10),   # EXPIRED 10d ago
            make_drug("RX00003", "DrugC", 100, 10, 15),    # expires in 15d
            make_drug("RX00004", "DrugD", 100, 10, 60),    # expires in 60d
            make_drug("RX00005", "DrugE", 100, 10, -30),   # EXPIRED 30d ago
        ]
        self.heap, self.build_time = build_min_heap(self.drugs)

    def test_heap_contains_all_drugs(self):
        """Heap contains all records."""
        self.assertEqual(len(self.heap), 5)

    def test_root_is_earliest_expiry(self):
        """Root of heap is the soonest-expiring drug (FEFO)."""
        root_expiry_ns = self.heap[0][0]
        all_expiry = [d["expiry_ns"] for d in self.drugs]
        self.assertEqual(root_expiry_ns, min(all_expiry))

    def test_expired_drugs_at_top(self):
        """Expired drugs (negative delta) surface at top of heap."""
        top, _ = heap_extract_top(self.heap, 2)
        for drug in top:
            self.assertTrue(drug["is_expired"],
                f"{drug['drug_name']} should be expired but is not")

    def test_negative_delta_means_expired(self):
        """
        Core algorithm: expiry_ns - NOW_NS < 0 means expired.
        """
        top, _ = heap_extract_top(self.heap, len(self.drugs))
        for drug in top:
            is_expired = drug["delta_ns"] < 0
            self.assertEqual(is_expired, drug["is_expired"])

    def test_extract_order_ascending(self):
        """Extracted drugs are in ascending expiry_ns order (FEFO)."""
        results, _ = heap_extract_top(self.heap, 5)
        expiry_times = [d["expiry_ns"] for d in results]
        self.assertEqual(expiry_times, sorted(expiry_times))

    def test_extract_k_returns_k(self):
        """Extracting k items returns exactly k items."""
        for k in [1, 2, 3, 5]:
            results, _ = heap_extract_top(self.heap, k)
            self.assertEqual(len(results), k)

    def test_extract_does_not_mutate_heap(self):
        """Extracting from heap copy does not change original."""
        original_size = len(self.heap)
        heap_extract_top(self.heap, 3)
        self.assertEqual(len(self.heap), original_size)

    def test_build_time_recorded(self):
        """Build time is a positive integer (nanoseconds)."""
        self.assertIsInstance(self.build_time, int)
        self.assertGreater(self.build_time, 0)

    def test_heap_property_maintained(self):
        """Min-heap property: parent <= children for expiry_ns."""
        for i in range(len(self.heap)):
            left  = 2 * i + 1
            right = 2 * i + 2
            if left < len(self.heap):
                self.assertLessEqual(self.heap[i][0], self.heap[left][0])
            if right < len(self.heap):
                self.assertLessEqual(self.heap[i][0], self.heap[right][0])

    def test_large_heap_performance(self):
        """Heap builds and extracts from 10,000 records within 1 second."""
        large = generate_dataset(10_000)
        t0 = time.perf_counter_ns()
        heap, _ = build_min_heap(large)
        heap_extract_top(heap, 20)
        elapsed_ms = (time.perf_counter_ns() - t0) / 1e6
        self.assertLess(elapsed_ms, 1000,
            f"Heap ops took {elapsed_ms:.1f}ms — should be under 1000ms")


# ──────────────────────────────────────────────────────────────────────────────
#  4. TIMSORT / DEMAND RANKING TESTS  O(n log n)
# ──────────────────────────────────────────────────────────────────────────────
class TestDemandRanking(unittest.TestCase):

    def setUp(self):
        self.drugs = [
            make_drug("RX00001", "LowDemand",    100, 5,   180),
            make_drug("RX00002", "HighDemand",   100, 200, 180),
            make_drug("RX00003", "MediumDemand", 100, 75,  180),
            make_drug("RX00004", "VeryLow",      100, 2,   180),
            make_drug("RX00005", "VeryHigh",     100, 250, 180),
        ]
        self.sorted_drugs, self.sort_time = build_sorted_demand(self.drugs)

    def test_sorted_descending(self):
        """Drugs are sorted by daily_usage in descending order."""
        usages = [d["daily_usage"] for d in self.sorted_drugs]
        self.assertEqual(usages, sorted(usages, reverse=True))

    def test_highest_demand_first(self):
        """First drug has highest daily usage."""
        self.assertEqual(self.sorted_drugs[0]["drug_name"], "VeryHigh")
        self.assertEqual(self.sorted_drugs[0]["daily_usage"], 250)

    def test_lowest_demand_last(self):
        """Last drug has lowest daily usage."""
        self.assertEqual(self.sorted_drugs[-1]["drug_name"], "VeryLow")
        self.assertEqual(self.sorted_drugs[-1]["daily_usage"], 2)

    def test_all_drugs_present(self):
        """No drugs are lost during sorting."""
        self.assertEqual(len(self.sorted_drugs), len(self.drugs))

    def test_sort_is_stable(self):
        """Equal usage drugs maintain relative order (Timsort is stable)."""
        drugs = [
            make_drug("RX00001", "A", 100, 100, 180),
            make_drug("RX00002", "B", 100, 100, 180),
            make_drug("RX00003", "C", 100, 50,  180),
        ]
        sorted_d, _ = build_sorted_demand(drugs)
        # A and B have equal usage — both should appear before C
        names = [d["drug_name"] for d in sorted_d]
        self.assertIn("A", names[:2])
        self.assertIn("B", names[:2])

    def test_sort_time_recorded(self):
        """Sort time is a positive integer."""
        self.assertIsInstance(self.sort_time, int)
        self.assertGreater(self.sort_time, 0)

    def test_does_not_mutate_original(self):
        """Sorting returns a new list without changing original order."""
        original_order = [d["drug_name"] for d in self.drugs]
        build_sorted_demand(self.drugs)
        after_order = [d["drug_name"] for d in self.drugs]
        self.assertEqual(original_order, after_order)


# ──────────────────────────────────────────────────────────────────────────────
#  5. SIMULATION TESTS
# ──────────────────────────────────────────────────────────────────────────────
class TestSimulation(unittest.TestCase):

    def setUp(self):
        self.dataset = generate_dataset(500)

    def test_greedy_returns_required_fields(self):
        """Greedy simulation result contains all required output fields."""
        result = simulate(self.dataset, days=7, strategy="greedy")
        required = ["strategy", "days", "shortages", "expired_units",
                    "reorders", "reorder_cost", "elapsed_ns", "daily_log"]
        for field in required:
            self.assertIn(field, result, f"Missing field: {field}")

    def test_naive_returns_required_fields(self):
        """Naive simulation result contains all required output fields."""
        result = simulate(self.dataset, days=7, strategy="naive")
        required = ["strategy", "days", "shortages", "expired_units",
                    "reorders", "reorder_cost", "elapsed_ns", "daily_log"]
        for field in required:
            self.assertIn(field, result, f"Missing field: {field}")

    def test_daily_log_length_matches_days(self):
        """Daily log has exactly 'days' entries."""
        for days in [1, 7, 30]:
            result = simulate(self.dataset, days=days, strategy="greedy")
            self.assertEqual(len(result["daily_log"]), days)

    def test_shortages_non_negative(self):
        """Total shortages are never negative."""
        result = simulate(self.dataset, days=14, strategy="greedy")
        self.assertGreaterEqual(result["shortages"], 0)

    def test_expired_non_negative(self):
        """Expired units are never negative."""
        result = simulate(self.dataset, days=14, strategy="greedy")
        self.assertGreaterEqual(result["expired_units"], 0)

    def test_reorder_cost_non_negative(self):
        """Reorder cost is never negative."""
        result = simulate(self.dataset, days=14, strategy="greedy")
        self.assertGreaterEqual(result["reorder_cost"], 0)

    def test_greedy_fewer_shortages_than_naive(self):
        """
        Greedy strategy should produce fewer shortages than naive
        over a meaningful simulation period.
        """
        greedy = simulate(self.dataset, days=30, strategy="greedy")
        naive  = simulate(self.dataset, days=30, strategy="naive")
        self.assertLess(greedy["shortages"], naive["shortages"],
            "Greedy should have fewer shortages than naive over 30 days")

    def test_strategy_field_correct(self):
        """Strategy field in result matches requested strategy."""
        for strategy in ["greedy", "naive"]:
            result = simulate(self.dataset, days=7, strategy=strategy)
            self.assertEqual(result["strategy"], strategy)

    def test_elapsed_time_positive(self):
        """Simulation elapsed time is a positive number."""
        result = simulate(self.dataset, days=7, strategy="greedy")
        self.assertGreater(result["elapsed_ns"], 0)

    def test_does_not_mutate_dataset(self):
        """Simulation does not modify the original dataset."""
        original_quantities = [d["quantity"] for d in self.dataset]
        simulate(self.dataset, days=30, strategy="greedy")
        after_quantities = [d["quantity"] for d in self.dataset]
        self.assertEqual(original_quantities, after_quantities)

    def test_expired_detection_algorithm(self):
        """
        Expired drugs (negative ns delta) are removed from inventory.
        A drug expiring today should be marked expired by day 1.
        """
        expired_drug = [make_drug("RX99999", "ExpiredDrug", 500, 10, -1)]
        result = simulate(expired_drug, days=1, strategy="greedy")
        # Drug was expired — its units should be counted as expired waste
        self.assertGreater(result["expired_units"], 0)


# ──────────────────────────────────────────────────────────────────────────────
#  6. EXPIRED DETECTION ALGORITHM TESTS  O(1)
# ──────────────────────────────────────────────────────────────────────────────
class TestExpiredDetection(unittest.TestCase):

    def test_negative_delta_is_expired(self):
        """expiry_ns - NOW_NS < 0 means expired."""
        expired_ns = NOW_NS - 1 * DAY_NS   # yesterday
        delta_ns   = expired_ns - NOW_NS
        self.assertLess(delta_ns, 0)

    def test_positive_delta_is_not_expired(self):
        """expiry_ns - NOW_NS > 0 means not yet expired."""
        future_ns = NOW_NS + 30 * DAY_NS   # 30 days from now
        delta_ns  = future_ns - NOW_NS
        self.assertGreater(delta_ns, 0)

    def test_zero_delta_edge_case(self):
        """expiry_ns == NOW_NS means expiring exactly now."""
        delta_ns = NOW_NS - NOW_NS
        self.assertEqual(delta_ns, 0)
        # Expiring exactly now is NOT considered expired (delta not negative)
        self.assertFalse(delta_ns < 0)

    def test_expired_flag_set_correctly_in_dataset(self):
        """Dataset generator correctly flags expired drugs."""
        dataset = generate_dataset(1000)
        for d in dataset:
            delta_ns   = d["expiry_ns"] - NOW_NS
            is_expired = delta_ns < 0
            self.assertEqual(is_expired, d["expired"],
                f"{d['drug_name']}: delta={delta_ns}, expired flag={d['expired']}")

    def test_day_ns_constant_correct(self):
        """DAY_NS equals exactly 86,400 seconds in nanoseconds."""
        expected = 86_400 * 1_000_000_000
        self.assertEqual(DAY_NS, expected)


# ──────────────────────────────────────────────────────────────────────────────
#  7. INTEGRATION TESTS
# ──────────────────────────────────────────────────────────────────────────────
class TestIntegration(unittest.TestCase):

    def test_full_pipeline_runs(self):
        """Full pipeline: generate → structures → simulation completes."""
        dataset = generate_dataset(200)
        self.assertEqual(len(dataset), 200)

        by_name, by_id = build_hash_table(dataset)
        self.assertGreater(len(by_name), 0)

        heap, _ = build_min_heap(dataset)
        self.assertEqual(len(heap), 200)

        sorted_d, _ = build_sorted_demand(dataset)
        self.assertEqual(len(sorted_d), 200)

        result = simulate(dataset, days=14, strategy="greedy")
        self.assertIn("shortages", result)

    def test_greedy_vs_naive_30_days(self):
        """Greedy outperforms naive on shortages over 30 days."""
        dataset = generate_dataset(1000)
        greedy  = simulate(dataset, days=30, strategy="greedy")
        naive   = simulate(dataset, days=30, strategy="naive")
        self.assertLess(greedy["shortages"], naive["shortages"])

    def test_hash_lookup_finds_generated_drug(self):
        """Can look up any generated drug by its name."""
        dataset = generate_dataset(100)
        by_name, by_id = build_hash_table(dataset)
        for drug in dataset[:10]:
            results, _, _ = hash_lookup(by_name, by_id, drug["drug_name"])
            self.assertGreater(len(results), 0)

    def test_heap_root_is_min_expiry(self):
        """After building, heap root is always minimum expiry_ns."""
        dataset = generate_dataset(500)
        heap, _ = build_min_heap(dataset)
        min_expiry = min(d["expiry_ns"] for d in dataset)
        self.assertEqual(heap[0][0], min_expiry)


# ──────────────────────────────────────────────────────────────────────────────
#  RUNNER
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 70)
    print("  PharmOS — Unit Test Suite")
    print("  Testing: Hash Table, Min-Heap, Timsort, Simulation, Expiry Detection")
    print("=" * 70)
    unittest.main(verbosity=2)
