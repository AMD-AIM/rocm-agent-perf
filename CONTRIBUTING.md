# Contributing

Use the [launch commands](AGENT_PLAYBOOK.md) for `-fa off` and `-fa on`. The two processes use `-dev ROCm0 -ngl 99 --jinja --lazy-mode auto -c 32768 -np 1 -b 2048 -ub 512 --cache-ram 0 -ctk f16 -ctv f16 -t 8 -tb 8 -lv 4 --log-timestamps`. Only the documented paired OOM fallback permits `-ub 256`. Leave optional features for the [reserve studies](catalogs/optimizations.md).

## Evidence package

1. Own only `submissions/<harness>__<model>__llamacpp__<gpu>/`. Start from [the template](submissions/_template/). Keep machine facts in `metrics.json`, observations and failure explanations in `summary.md`, and human stars in `human_review.json`. Preserve any existing review. Use `anonymous` for the submitter and leave the reviewer blank or use `panel`.
2. Supply the locked revision, all ordered main-file digests, GPU and build metadata. Keep the task lock digest. Choose `runs_per_task` of 1 or 3. Copy the per-task attempt object once per repeat in matching order. Record integer `score` of 0 or 100, `wall_s`, peak MiB and confirmed auxiliary IDs. For a failure add a short `failure` category. A missing measurement stays pending. `interaction` is true or false only with a verified observation.
3. Supply T1 first and follow-up timings, T2 post-test wait and T3 effective token count for passes. Add one log per attempt as described in the [playbook](AGENT_PLAYBOOK.md). Leave unmeasured references null. Use the common frozen reference for every harness if available. Let `python3 tools/metrics.py "$PACKAGE"` recompute totals, rates, intervals and comparisons. Review the output before saving. Suppress ratios below the gate.
4. Keep `standard-v1` at the package root. Put independently graded `rocm-backend-v1` or `stress-v1` evidence under `suites/<suite>/` with the same submission ID, separate metrics and summary, and dedicated `logs/stage0.log` and `logs/stage1.log`. Provide only the specialty task scores, means, timing, rates, TPOT and VRAM. For B1 require both live grades and `gpu_verification` set to `graded` in both stages. Keep the shared human review at the root. Specialty results are unranked.
5. Submit only your package. A maintainer regenerates the board after merging. Preview in a clean copy.

```bash
python3 -B -m unittest discover -s tests -v
python3 tools/ci_verify.py
python3 tools/build_leaderboard.py
python3 tools/build_leaderboard.py --check
```

## Public data review

Keep names, handles, account identifiers, host and home paths, IP addresses, port numbers, secrets, auth headers, search redirects, raw traces, model files and media outside Git. Use anonymous evidence IDs and reviewed UTF-8 excerpts. Check file names, embedded fields and the staged diff manually. Automated patterns cannot recognize every personal name or prove provenance. Never share the original recordings, login material, native session data or private training fixtures.
