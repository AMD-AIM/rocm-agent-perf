# Contributing

Three rules keep parallel benchmarking across contributors clean and conflict-free.

1. **One `Harness × Model × Backend × GPU` tuple lives in one self-contained folder under `submissions/`.**
   Contributors divide work by **Agent Harness** while sharing the locked models (`catalogs/models.md`), inference backend conventions (`catalogs/backends.md`), task suites (`tasks/suites.json`), and two-stage measurement rules (`BENCHMARK_GUIDE.md` and `AGENT_PLAYBOOK.md`). Add or update only your own folder `submissions/<harness>__<model>__<backend>__<gpu>/`. Do not hand-edit another contributor's submission folder unless coordinating an explicit review update.

2. **Machine metrics and human UX ratings live in separate files.**
   - `metrics.json` stores objective measurements (`Stage 0` initial speed, `Stage 1` preliminary optimized speed, optional `Stage 2` kernel-patch speed, native `llama-server` token rates, cache reuse, and `0–100` task rubric scores).
   - `human_review.json` stores subjective evaluations filled by the contributor or reviewer after watching the screen recording (UI & streaming polish, ecosystem recognition, and interactive smoothness).
   - Scripts (`tools/parse_llama_log.py`, `tools/build_leaderboard.py`) **never overwrite** an existing `human_review.json`.

3. **Validate and preview locally.** Work in a clean checkout or a separate preview copy. Submit changes only under your assigned directory. The maintainer regenerates `LEADERBOARD.md` on the merged tree. Do not overwrite someone else's pending edits to the shared board.

   ```bash
   python3 tools/ci_verify.py
   python3 tools/build_leaderboard.py
   python3 tools/build_leaderboard.py --check
   ```

   CI checks the working tree and the evidence format. Also inspect the exact files to be committed and verify client routing. A startup excerpt alone cannot establish where a client sent every request.

### Separate evidence for multiple suites

Keep `standard-v1` at the four-part package root. For the same tuple, add `suites/rocm-backend-v1/` with its own `metrics.json`, `logs/` and `summary.md`. Keep `submission_id` equal to the four-part basename, use `suite: rocm-backend-v1` and score just `B1-hip-reduction-opt` in each stage. Share the root `human_review.json`. Never copy a standard score into an optional suite or replace the root metrics. Require a live GPU grade for each B1 run. Put unverified results in private notes. The same directory convention supports a separately verified `stress-v1`.

Use the [scoring rules](catalogs/metrics-and-scoring.md) for incomplete evidence and the 60-point threshold. For new reviews use integer stars from 1 to 5 or `pending`. Keep recordings and images outside the repository. Record only approved references in `media/README.md`.

## Never Commit Large Binaries or Secrets

Model weights (`*.gguf`), virtual environments, raw multi-hundred-megabyte screen recordings (`*.mp4`, `*.mkv`), and API keys stay outside Git. In `submissions/<id>/media/README.md`, record the sanitized artifact ID, duration and approved reference alongside sanitized `llama-server` startup and timing log excerpts in `submissions/<id>/logs/`.
