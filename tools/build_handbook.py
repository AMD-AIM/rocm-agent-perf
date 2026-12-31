#!/usr/bin/env python3
"""Rebuild the public synthetic handbook and the exact inline first turn."""

from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[1] / "tasks/T1-spec-review-qa"
REQUEST = """Use only the handbook below. No tools on any turn. Return one JSON object with keys rows, total_ms and decision. The rows table must list production gates A through F in order, each as [letter, section number, final backlog, final wait in ms]. Sum final waits and apply the release rule. Use integers and uppercase labels.

"""
INTRO = """# ROCm deployment handbook

This is a synthetic acceptance test for a cluster that serves document queries on a single accelerator per node. The candidate build will replace the current build on a live queue. Each numbered section covers one control. Only the six production records for gates A through F authorize the change. Other records describe drills. They are retained to help a new shift review an incident.

The release rule is inclusive. Write SWITCH if the sum of the six final waits is at most 40 ms and every final backlog is at most 12 jobs. Otherwise write HOLD. Use the signed final readings even if an initial inspection gave a better result. A later signed correction replaces exactly the field it names. Section numbers are the integers in the headings.

Each control also has a trace from a separate dry run. Read each row from left to right as samples taken one second apart. All three counters restart on a new row. Ready counts completed probes, busy counts active workers and late counts missed polls. None of these samples replaces an inspection. A missing sample is recorded as a gap in the shift log, never as a zero.
"""
# Each tuple names a control, its direct observable and a fault to rule out.
CONTROLS = [
    ("Host inventory", "board count", "a second card is visible to the service"),
    ("Driver selection", "driver build", "the boot image points to an older driver"),
    ("Device binding", "active device", "the process opens a second device after the first job"),
    ("Power policy", "power limit", "a previous job left a lower power cap"),
    ("Thermal state", "edge temperature", "the fan controller is slow to recover after a burst"),
    ("Clock source", "clock offset", "the host clock jumps during a sample"),
    ("File transfer", "part count", "the last weight file is still being copied"),
    ("Weight identity", "file digest", "the active link selects a stale weight file"),
    ("Page access", "read count", "a slow mount delays the first page read"),
    ("Model structure", "layer count", "a partial file drops the final output layer"),
    ("Text conversion", "token count", "the input path adds a second start token"),
    ("Template choice", "role order", "the template moves a tool result before its call"),
    ("Memory budget", "free memory", "a second job takes space reserved for the next prompt"),
    ("Layer placement", "device layer count", "the last layer stays in host memory"),
    ("Cache type", "value format", "the cache silently uses a wider data type"),
    ("Graph capture", "graph count", "a change in input shape triggers a new graph"),
    ("Input blocks", "block size", "the last block is shorter than the valid remainder"),
    ("Output checks", "last token", "a stop rule drops the final word"),
    ("Queue entry", "arrival order", "a retry takes the place of an older request"),
    ("Slot selection", "slot index", "two sessions claim the same slot"),
    ("Prefix reuse", "prefix length", "a clock field changes at the start of the prompt"),
    ("Turn order", "message count", "an early reply is missing from the third turn"),
    ("Stream delivery", "first text time", "an empty event is counted as visible text"),
    ("Client limits", "request deadline", "the client stops while the server is still working"),
    ("Tool selection", "tool name", "the model selects a tool outside the approved set"),
    ("Result delivery", "call number", "a late tool result is attached to a new call"),
    ("Test execution", "test count", "the test command reports success with no tests"),
    ("File changes", "change count", "a tool writes the result into the input copy"),
    ("Task recovery", "retry count", "the client repeats an edit after a lost reply"),
    ("Session close", "last event time", "a title request starts after the answer is visible"),
    ("Queue drain", "open job count", "a worker still owns an unfinished job"),
    ("Snapshot check", "snapshot size", "the saved state omits the last accepted change"),
    ("Standby start", "ready time", "the spare process reports ready before loading weights"),
    ("Traffic transfer", "route count", "both builds receive the same live request"),
    ("Return path", "restore time", "the return route still targets the candidate build"),
    ("Evidence review", "record count", "a failed attempt is missing from the final ledger"),
]
ACTIONS = [
    "Match the physical slot label with the device list from the current boot. Remove any spare board from the assignment before repeating the check. Keep the record of the first selection.",
    "Compare the loaded driver with the version shown by the package manager. A pending update can change the package list while the old driver remains active until the next restart.",
    "Follow the device handle from the loader to the first compute job. A single visible device in the client menu does not establish where the service placed its layers.",
    "Read the limit before and after a long request. A clock drop at a fixed power limit can be expected under load. Record both values before changing the test schedule.",
    "Check the gap between edge and junction readings over several samples. A single hot reading may follow a short burst. Wait for the same starting temperature before each comparison.",
    "Compare elapsed times against a local steady clock. A change in wall time can move a log line into the wrong minute without changing the duration of the request.",
    "Wait for the transfer to close before counting bytes. Compare every part with its own expected size. A matching total can hide two parts stored under the wrong names.",
    "Compute the digest on the file opened for service. Check the first and last part in the declared order. Leave the previous link in place until the full list agrees.",
    "Read one page at each end of the volume and compare it with a second pass. Keep storage wait separate from the time taken to transfer data to the card.",
    "Trace the final projection from the model header to the load record. Count shared layers only once and record any weight that the loader has reused for the output.",
    "Encode a fixed sentence with a leading space and a final line break. Compare token identifiers before adding a template. Repeat with the actual role markers around the same text.",
    "Send a test call that returns a short number. Confirm that the next request contains the call followed by its result and that both carry the same call identifier.",
    "Reserve room for the largest input before accepting another job. Watch allocated bytes over the entire load and first request. A reading taken at rest can miss the peak.",
    "Match the number of layers assigned to the device with the total reported by the loader. Record mapped host pages separately and inspect the location of the main compute buffers.",
    "Read the key and value types from the allocated cache. Check the byte count for a single position before filling the full window. Include any temporary conversion buffer in the peak.",
    "Repeat the same shape twice before testing a different length. Count graph builds and updates separately. An update can take time even if the number of stored graphs stays fixed.",
    "Use a document one token longer than a full block. Track the last input position through evaluation and verify that it appears in the history for the next request.",
    "Place the test word immediately before a valid stop marker. Inspect the raw completion and the displayed version. Check whether the client has removed valid text along with the marker.",
    "Compare the order in which the server accepted jobs with the order in which it started work. Keep a link from each retry to its original position in the queue.",
    "Record the active slot before each request and again after completion. Test with two distinct first messages. Check the selected history against the session that supplied the new text.",
    "Find the first input token that differs between the two requests. Count the stored prefix before processing any new blocks. Keep a record of changes to tool order and time fields.",
    "Compare the received list with the original question and answer pairs. A matching number of messages is insufficient if an old answer has been replaced by a summary of the conversation.",
    "Ignore events that carry only a role or a heartbeat. Keep separate times for first real content and first visible answer. Record how the client handles a call with no text.",
    "Observe the server after the client closes the connection. Mark whether generation continued and whether a new attempt was sent. An abandoned request can hold a slot well past the deadline.",
    "Compare each requested action with the list of tools visible at the start of the session. A printed request in the answer is text until the client dispatches the action.",
    "Use two calls with distinct short results. Delay the first response until the second arrives. Check the returned identifiers and the order of the messages presented to the model.",
    "Run the original tests from an independent copy. Count failures and skipped cases separately. Confirm that the new test fails on the previous implementation with an assertion about its behavior.",
    "Compare the directory tree with a clean copy after the session closes. Include hidden files in the comparison. Check every new path before reading the result or accepting a change.",
    "Repeat a small edit after a simulated interruption. Check the final file for two copies of the same change. Match the recovered task with the last confirmed write on disk.",
    "Wait through the agreed quiet period before stopping the service. Count extra requests even if their replies were never displayed. Keep their input and output totals separate from the main task.",
    "Compare accepted jobs with final replies and cancellations. A queue can appear empty while workers still have active requests. Wait for both the queue and the active set to clear.",
    "Open a copy of the saved state in a new process. Confirm that the last accepted change is present. A matching file size alone cannot establish that the contents are current.",
    "Send a real short query after the ready signal. Check that the reply came from the spare process. Save the time between the ready signal and the first successful response.",
    "Use one request with a unique test number and inspect the records of both builds. Match the number to exactly one completed reply before sending the next group of requests.",
    "Move a test job back to the previous build. Read its version from the serving process and check the active route again after the client has opened a fresh connection.",
    "Join the attempt ledger with the service records by test number. Retain each failed request with its original ending. Flag any missing evidence for review before issuing the release decision.",
]
GROUPS = [
    """Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits.""",
    """Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output.""",
    """Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use.""",
    """Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background.""",
    """Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message.""",
    """Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete.""",
]
CHECKS = [
    """Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time.""",
    """Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order.""",
    """Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record.""",
    """Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status.""",
    """Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second.""",
    """Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task.""",
]
GATES = {
    3: ("A", 13, 11, 8, 7),
    8: ("B", 9, 14, 6, 9),
    14: ("C", 16, 8, 12, 4),
    20: ("D", 10, 17, 7, 8),
    27: ("E", 21, 12, 11, 6),
    35: ("F", 7, 9, 3, 5),
}


def handbook():
    rng = Random(7163)
    parts = [INTRO]
    for index, (title, metric, fault) in enumerate(CONTROLS, 1):
        group, step = divmod(index - 1, 6)
        label, jobs, wait, final_jobs, final_wait = GATES.get(
            index, ("training", rng.randrange(7, 30), rng.randrange(5, 20),
                    rng.randrange(3, 15), rng.randrange(3, 12)))
        record = "Production gate " + label if index in GATES else "Practice record only"
        lines = [
            f"## {index}. {title}",
            f"The primary signal for this control is the {metric}. Check whether {fault}. "
            f"Use the {['blue', 'green', 'gold'][index % 3]} queue for this full inspection cycle. "
            "Only the shift running the test may close its record.",
            GROUPS[group] + " " + ACTIONS[index - 1],
            f"**{record}.** Initial inspection recorded {jobs} jobs in the backlog and a wait of {wait} ms. "
            f"The signed final inspection recorded {final_jobs} jobs in the backlog and a wait of {final_wait} ms.",
            CHECKS[(step + group) % 6] + " The following dry run covers this control. The three groups on each line are ready, busy and late.",
        ]
        rows = ["Run | Ready | Busy | Late", "--- | --- | --- | ---"]
        for run in range(1, 5):
            samples = [" ".join(str(rng.randrange(limit)) for _ in range(6)) for limit in (10, 8, 3)]
            rows.append(f"{run} | " + " | ".join(samples))
        lines.append("\n".join(rows))
        lines.append(f"Check all lines before closing the record. If the {metric} cannot be confirmed, keep the record open. "
                     f"Send the next shift the two readings and the section number. "
                     f"Keep the original trace for {2 + index % 5} weeks after the check closes.\n")
        parts.append("\n\n".join(lines))
    return "\n".join(parts)


if __name__ == "__main__":
    text = handbook()
    (ROOT / "workspace/rocm_deployment_handbook.md").write_bytes(text.encode())
    (ROOT / "prompts/turn1.txt").write_bytes((REQUEST + text).encode())
