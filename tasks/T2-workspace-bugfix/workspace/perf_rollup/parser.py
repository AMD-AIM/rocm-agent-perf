"""Parse per-request CSV rows emitted by benchmark runners."""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class RunRecord:
    run_id: str
    stage: str
    passed: bool
    wall_s: float
    cache_tokens: int
    prompt_eval_tokens: int
    decode_tps: float


def compute_cache_hit_pct(cache_tokens: int, prompt_eval_tokens: int) -> float:
    """Return prefix cache hit percentage in [0.0, 100.0].

    Total prompt tokens for a request equal cached prefix tokens plus
    newly evaluated prompt tokens. If total prompt tokens are 0, return 0.0.
    """
    if cache_tokens < 0 or prompt_eval_tokens < 0:
        raise ValueError("Token counts must be non-negative")
    if cache_tokens == 0 and prompt_eval_tokens == 0:
        return 0.0
    # BUG 1: divides by prompt_eval_tokens only instead of total prompt tokens!
    return round(100.0 * cache_tokens / prompt_eval_tokens, 2)


def load_records(csv_path: Path) -> List[RunRecord]:
    records: List[RunRecord] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(
                RunRecord(
                    run_id=row["run_id"].strip(),
                    stage=row["stage"].strip(),
                    passed=row["passed"].strip().lower() in {"1", "true", "yes"},
                    wall_s=float(row["wall_s"]),
                    cache_tokens=int(row["cache_tokens"]),
                    prompt_eval_tokens=int(row["prompt_eval_tokens"]),
                    decode_tps=float(row["decode_tps"]),
                )
            )
    return records
