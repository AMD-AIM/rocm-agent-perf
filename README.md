# rocm-agent-perf

How much does Flash Attention change the time a user waits for a correct result? This repository compares agent harnesses on one AMD ROCm GPU. It records task outcomes, latency, memory, native engine rates and independently reviewed screen evidence.

The [board](LEADERBOARD.md) starts with no Round 2 submissions. The [72 historical attempts](foundations/round1-stress-study/README.md) used different tasks and remain unranked.

## Run the shared experiment

Assign one [harness and entry mode](catalogs/harnesses.md) per contributor. Use all four [locked Q4_K_M models](catalogs/models.md), the same HIP build of [llama.cpp](catalogs/backends.md) and the [locked tasks](tasks/tasks.lock.json). Start a fresh process per attempt. In these two commands `MODEL` points to the identical local main file or first shard. Run them separately.

```bash
llama-server -m "$MODEL" -dev ROCm0 -ngl 99 --jinja --lazy-mode auto -c 32768 -np 1 -b 2048 -ub 512 --cache-ram 0 -ctk f16 -ctv f16 -t 8 -tb 8 -lv 4 --log-timestamps -fa off --log-file "$OFF_LOG"
llama-server -m "$MODEL" -dev ROCm0 -ngl 99 --jinja --lazy-mode auto -c 32768 -np 1 -b 2048 -ub 512 --cache-ram 0 -ctk f16 -ctv f16 -t 8 -tb 8 -lv 4 --log-timestamps -fa on --log-file "$ON_LOG"
```

Stage 0 is `-fa off`. Stage 1 is `-fa on`. A documented 48 GB memory failure on the full off input permits `-ub 256` on **both** sides for that model. Keep the failed run. All [other tuning](catalogs/optimizations.md) is deferred.

| Start here | What it covers |
|---|---|
| [Benchmark guide](BENCHMARK_GUIDE.md) | Assignment, recording and review |
| [Agent playbook](AGENT_PLAYBOOK.md) | Preflight, isolation, grading, metrics and optional four-slot service test |
| [Task index](tasks/README.md) | Three-turn English handbook, Python regression, CSV report, specialty and historical suites |
| [Metrics and scoring](catalogs/metrics-and-scoring.md) | Matched repeats, common models, objective score and read-only stars |
| [Contribution guide](CONTRIBUTING.md) | Package format and privacy checks |
| [Foundations](foundations/README.md) | Historical engine, kernel and stress evidence |

## Verify locally

Use Python 3.10 or newer. CI, log parsing, the service driver and the board use the standard library. Live T3 grading also needs a local model tokenizer and an offline tokenizer library. B1 requires a separate live GPU check.

```bash
python3 -B -m unittest discover -s tests -v
python3 tools/ci_verify.py
python3 tools/build_leaderboard.py --check
```
