# Contributor benchmark guide

Run the same three tasks on each [locked model](catalogs/models.md). One pair per task gives 24 attempts per harness for a pilot. Three pairs give 72 attempts for a formal comparison. Decide which entry mode, build, tool set, timing boundary, repeats and calibration references to use before testing.

## Prepare the pair

Use an isolated, offline client profile and one idle ROCm GPU. Confirm the client can read a file, change it, run tests and receive tool results on a disposable sample. Check local routing for every model call, including helpers. Disable external search, cloud fallback and cross-task memory. Retain the same tool schemas in both stages.

Use one command per attempt. Substitute the same local GGUF and distinct private log files. Keep the process running across all three T1 turns.

```bash
llama-server -m "$MODEL" -dev ROCm0 -ngl 99 --jinja --lazy-mode auto -c 32768 -np 1 -b 2048 -ub 512 --cache-ram 0 -ctk f16 -ctv f16 -t 8 -tb 8 -lv 4 --log-timestamps -fa off --log-file "$OFF_LOG"
llama-server -m "$MODEL" -dev ROCm0 -ngl 99 --jinja --lazy-mode auto -c 32768 -np 1 -b 2048 -ub 512 --cache-ram 0 -ctk f16 -ctv f16 -t 8 -tb 8 -lv 4 --log-timestamps -fa on --log-file "$ON_LOG"
```

Only the FA switch changes inference. If off at 512 runs out of memory on the full input on a 48 GB card, retain the failure and repeat **both** sides with `-ub 256` for that model across harnesses. Do not reduce the document, add a speculative head, change the number of slots or load a patched backend.

## Capture the client experience

1. Follow the [playbook](AGENT_PLAYBOOK.md) to preflight the device, prepare fresh workspaces and validate the task lock. Alternate the order of off and on. Keep the original attempt number even after a task failure.
2. In a desktop client, select an isolated custom model and verify the active session uses the assigned local base URL. Paste the whole T1 first turn as text. Send follow-ups only after each answer ends. Watch for attachment conversion, history truncation and unexpected model changes.
3. Record comparable screen or terminal views during both stages. Include the first real content, the return from the successful test run and the report delivery. Observe another 30 seconds for helper calls. Keep original footage and raw logs private. Retain failed attempts as well as successful ones.
4. Grade the captured outputs and verify scope from the event record. Report timed out or incorrect work as failed. Missing evidence stays pending. Follow [metrics and scoring](catalogs/metrics-and-scoring.md) for repeats and report latency.
5. Create one [submission](CONTRIBUTING.md) per model. A reviewer can assign integer stars from 1 to 5 for visual polish, ecosystem recognition and interaction feel. Leave unreviewed entries pending. The board reads these values without changing them.

## Brief for an execution agent

> Use the agent playbook with the assigned harness and locked four-model set. Capture one matched pilot or the agreed three repeats. Hold the process arguments constant except for FA and the private log destination. Grade T1, T2 and T3 in disposable copies. Preserve failures, evidence gaps and the original human reviews. Recompute the metrics and run CI. Return the four package paths and limitations. Keep all source logs and media off the public tree.

The optional four-slot benchmark measures the shared service. It contributes no points to individual clients.
