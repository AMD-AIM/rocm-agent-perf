import unittest

from perf_rollup.aggregator import compute_stage_speedup, median_passing_wall_s, summarize_stage
from perf_rollup.parser import RunRecord, compute_cache_hit_pct


class TestPerfRollup(unittest.TestCase):
    def test_empty_tokens_returns_zero(self):
        self.assertEqual(compute_cache_hit_pct(0, 0), 0.0)

    def test_cache_hit_percentage_uses_total_prompt_tokens(self):
        # 6000 cached + 2000 newly evaluated = 8000 total -> 75.0%
        self.assertAlmostEqual(compute_cache_hit_pct(6000, 2000), 75.0)

    def test_fast_failed_runs_excluded_from_median_and_speedup(self):
        records = [
            RunRecord("r1", "stage0", False, 1.5, 0, 500, 0.0),   # fast crash, must ignore!
            RunRecord("r2", "stage0", True, 90.0, 4000, 4000, 22.0),
            RunRecord("r3", "stage0", True, 100.0, 4000, 4000, 21.0),
            RunRecord("r4", "stage1", False, 0.8, 0, 100, 0.0),   # fast crash, must ignore!
            RunRecord("r5", "stage1", True, 30.0, 6000, 2000, 65.0),
            RunRecord("r6", "stage1", True, 33.333, 6000, 2000, 64.0),
        ]
        self.assertAlmostEqual(median_passing_wall_s(records, "stage0"), 95.0)
        self.assertAlmostEqual(compute_stage_speedup(records), 3.0, places=2)

    def test_summarize_stage_counts(self):
        records = [
            RunRecord("r1", "stage1", True, 25.0, 3000, 1000, 70.0),
            RunRecord("r2", "stage1", False, 2.0, 0, 1000, 0.0),
        ]
        summary = summarize_stage(records, "stage1")
        self.assertEqual(summary["attempts"], 2)
        self.assertEqual(summary["passes"], 1)
        self.assertAlmostEqual(summary["cache_hit_pct"], 75.0)


if __name__ == "__main__":
    unittest.main()
