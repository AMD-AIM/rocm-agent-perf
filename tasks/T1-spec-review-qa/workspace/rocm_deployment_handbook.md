# ROCm deployment handbook

This is a synthetic acceptance test for a cluster that serves document queries on a single accelerator per node. The candidate build will replace the current build on a live queue. Each numbered section covers one control. Only the six production records for gates A through F authorize the change. Other records describe drills. They are retained to help a new shift review an incident.

The release rule is inclusive. Write SWITCH if the sum of the six final waits is at most 40 ms and every final backlog is at most 12 jobs. Otherwise write HOLD. Use the signed final readings even if an initial inspection gave a better result. A later signed correction replaces exactly the field it names. Section numbers are the integers in the headings.

Each control also has a trace from a separate dry run. Read each row from left to right as samples taken one second apart. All three counters restart on a new row. Ready counts completed probes, busy counts active workers and late counts missed polls. None of these samples replaces an inspection. A missing sample is recorded as a gap in the shift log, never as a zero.

## 1. Host inventory

The primary signal for this control is the board count. Check whether a second card is visible to the service. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits. Match the physical slot label with the device list from the current boot. Remove any spare board from the assignment before repeating the check. Keep the record of the first selection.

**Practice record only.** Initial inspection recorded 25 jobs in the backlog and a wait of 7 ms. The signed final inspection recorded 14 jobs in the backlog and a wait of 10 ms.

Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 1 2 8 8 9 3 | 0 2 2 1 4 1 | 1 1 0 2 0 0
2 | 0 3 1 8 6 4 | 6 6 3 1 5 1 | 0 1 1 1 2 2
3 | 3 1 8 0 3 5 | 1 2 4 0 6 3 | 0 0 0 0 1 2
4 | 6 0 0 4 1 0 | 6 1 6 7 2 2 | 0 2 2 2 1 0

Check all lines before closing the record. If the board count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 2. Driver selection

The primary signal for this control is the driver build. Check whether the boot image points to an older driver. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits. Compare the loaded driver with the version shown by the package manager. A pending update can change the package list while the old driver remains active until the next restart.

**Practice record only.** Initial inspection recorded 14 jobs in the backlog and a wait of 16 ms. The signed final inspection recorded 4 jobs in the backlog and a wait of 7 ms.

Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 1 9 5 9 3 1 | 6 4 6 2 1 1 | 0 2 0 1 0 1
2 | 7 9 9 5 5 6 | 2 4 6 3 3 0 | 2 1 2 0 0 1
3 | 4 3 0 7 1 8 | 5 0 2 3 4 1 | 2 1 2 1 1 0
4 | 0 9 3 8 1 7 | 1 3 7 6 7 7 | 0 2 1 1 0 1

Check all lines before closing the record. If the driver build cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 3. Device binding

The primary signal for this control is the active device. Check whether the process opens a second device after the first job. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits. Follow the device handle from the loader to the first compute job. A single visible device in the client menu does not establish where the service placed its layers.

**Production gate A.** Initial inspection recorded 13 jobs in the backlog and a wait of 11 ms. The signed final inspection recorded 8 jobs in the backlog and a wait of 7 ms.

Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 1 8 2 8 2 3 | 7 5 3 3 2 2 | 0 1 0 0 0 0
2 | 3 8 7 1 8 9 | 7 2 5 7 2 1 | 2 0 1 0 2 0
3 | 4 9 9 0 7 3 | 3 7 4 1 2 4 | 2 1 2 2 2 2
4 | 4 4 0 0 1 3 | 4 4 4 7 6 0 | 0 0 0 0 1 0

Check all lines before closing the record. If the active device cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 4. Power policy

The primary signal for this control is the power limit. Check whether a previous job left a lower power cap. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits. Read the limit before and after a long request. A clock drop at a fixed power limit can be expected under load. Record both values before changing the test schedule.

**Practice record only.** Initial inspection recorded 26 jobs in the backlog and a wait of 18 ms. The signed final inspection recorded 11 jobs in the backlog and a wait of 5 ms.

Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 2 1 1 9 7 0 | 2 5 4 5 4 7 | 1 2 2 0 2 0
2 | 1 9 9 3 5 7 | 2 5 5 5 3 5 | 2 0 1 1 1 0
3 | 0 1 9 3 8 9 | 6 1 2 5 0 0 | 0 1 2 2 1 2
4 | 6 5 0 2 7 5 | 2 6 5 0 3 5 | 2 0 2 2 0 0

Check all lines before closing the record. If the power limit cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 5. Thermal state

The primary signal for this control is the edge temperature. Check whether the fan controller is slow to recover after a burst. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits. Check the gap between edge and junction readings over several samples. A single hot reading may follow a short burst. Wait for the same starting temperature before each comparison.

**Practice record only.** Initial inspection recorded 12 jobs in the backlog and a wait of 17 ms. The signed final inspection recorded 3 jobs in the backlog and a wait of 6 ms.

Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 1 0 0 5 5 9 | 4 3 4 0 7 0 | 2 2 0 0 0 2
2 | 1 1 2 0 4 9 | 2 4 1 6 6 6 | 1 2 2 2 2 2
3 | 2 9 1 3 0 1 | 6 0 4 1 2 2 | 1 2 0 1 1 0
4 | 3 6 3 0 6 8 | 4 7 1 2 5 5 | 0 0 1 0 2 2

Check all lines before closing the record. If the edge temperature cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 6. Clock source

The primary signal for this control is the clock offset. Check whether the host clock jumps during a sample. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Start with no model in memory. Take a reading before the service opens the device and a second reading as soon as it reports ready. Keep the power policy fixed for both readings. If a second process starts during this interval, save the two readings with a note and repeat the entire check after the process exits. Compare elapsed times against a local steady clock. A change in wall time can move a log line into the wrong minute without changing the duration of the request.

**Practice record only.** Initial inspection recorded 21 jobs in the backlog and a wait of 12 ms. The signed final inspection recorded 12 jobs in the backlog and a wait of 4 ms.

Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 0 4 3 5 2 8 | 4 4 0 7 7 7 | 1 1 0 0 0 0
2 | 3 2 1 0 1 1 | 0 1 3 4 3 4 | 2 0 1 2 2 1
3 | 7 0 0 7 2 4 | 0 2 6 5 3 7 | 2 0 1 0 0 1
4 | 7 4 0 1 1 8 | 4 5 1 4 0 5 | 0 0 1 2 2 2

Check all lines before closing the record. If the clock offset cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 7. File transfer

The primary signal for this control is the part count. Check whether the last weight file is still being copied. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output. Wait for the transfer to close before counting bytes. Compare every part with its own expected size. A matching total can hide two parts stored under the wrong names.

**Practice record only.** Initial inspection recorded 11 jobs in the backlog and a wait of 18 ms. The signed final inspection recorded 13 jobs in the backlog and a wait of 6 ms.

Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 5 6 9 3 7 7 | 3 4 2 2 0 1 | 0 0 1 2 1 0
2 | 4 1 4 9 7 8 | 0 5 0 0 0 6 | 2 0 0 1 2 2
3 | 5 7 9 6 3 2 | 6 1 1 3 2 6 | 0 0 2 1 2 0
4 | 6 0 0 7 5 8 | 3 3 7 6 5 7 | 2 1 0 1 1 2

Check all lines before closing the record. If the part count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 8. Weight identity

The primary signal for this control is the file digest. Check whether the active link selects a stale weight file. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output. Compute the digest on the file opened for service. Check the first and last part in the declared order. Leave the previous link in place until the full list agrees.

**Production gate B.** Initial inspection recorded 9 jobs in the backlog and a wait of 14 ms. The signed final inspection recorded 6 jobs in the backlog and a wait of 9 ms.

Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 9 9 0 0 8 6 | 2 0 0 4 3 5 | 2 0 2 1 2 1
2 | 6 9 6 9 0 7 | 2 0 2 1 5 6 | 1 2 2 0 2 0
3 | 7 2 8 0 4 2 | 3 7 6 5 0 3 | 1 2 2 1 1 1
4 | 2 6 8 5 1 9 | 1 4 4 3 7 6 | 2 1 2 2 1 0

Check all lines before closing the record. If the file digest cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 9. Page access

The primary signal for this control is the read count. Check whether a slow mount delays the first page read. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output. Read one page at each end of the volume and compare it with a second pass. Keep storage wait separate from the time taken to transfer data to the card.

**Practice record only.** Initial inspection recorded 11 jobs in the backlog and a wait of 7 ms. The signed final inspection recorded 6 jobs in the backlog and a wait of 9 ms.

Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 4 8 4 3 1 0 | 7 4 4 7 5 3 | 0 1 0 2 0 0
2 | 1 3 8 0 1 4 | 1 5 7 2 7 6 | 1 2 1 1 2 1
3 | 9 6 7 1 7 3 | 0 6 0 1 5 1 | 2 2 2 1 2 0
4 | 1 7 3 5 4 8 | 0 6 4 5 5 4 | 2 0 0 2 1 2

Check all lines before closing the record. If the read count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 10. Model structure

The primary signal for this control is the layer count. Check whether a partial file drops the final output layer. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output. Trace the final projection from the model header to the load record. Count shared layers only once and record any weight that the loader has reused for the output.

**Practice record only.** Initial inspection recorded 28 jobs in the backlog and a wait of 17 ms. The signed final inspection recorded 11 jobs in the backlog and a wait of 10 ms.

Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 0 7 5 9 3 3 | 2 3 4 4 7 4 | 1 0 0 2 2 0
2 | 2 3 4 7 1 4 | 5 7 5 0 7 1 | 2 0 2 2 2 0
3 | 1 3 3 0 3 2 | 6 7 4 0 3 5 | 2 1 0 0 0 1
4 | 8 9 3 7 0 0 | 2 6 0 6 3 5 | 2 0 0 1 1 1

Check all lines before closing the record. If the layer count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 11. Text conversion

The primary signal for this control is the token count. Check whether the input path adds a second start token. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output. Encode a fixed sentence with a leading space and a final line break. Compare token identifiers before adding a template. Repeat with the actual role markers around the same text.

**Practice record only.** Initial inspection recorded 18 jobs in the backlog and a wait of 19 ms. The signed final inspection recorded 4 jobs in the backlog and a wait of 7 ms.

Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 9 7 3 5 8 3 | 4 7 5 6 1 7 | 2 1 1 1 1 2
2 | 4 1 5 4 1 3 | 3 1 5 6 3 1 | 2 2 1 1 1 2
3 | 0 9 3 0 2 4 | 0 7 1 6 1 0 | 1 1 2 1 1 2
4 | 2 9 9 9 7 5 | 0 0 7 2 0 1 | 1 0 2 1 2 0

Check all lines before closing the record. If the token count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 12. Template choice

The primary signal for this control is the role order. Check whether the template moves a tool result before its call. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Mount the release volume for reading only. Open each part in order and keep the first successful read separate from any later pass over the same pages. Compare the manifest with the list of parts the service actually opened. Stop before issuing a live query if the two lists disagree, even when a small test produces plausible output. Send a test call that returns a short number. Confirm that the next request contains the call followed by its result and that both carry the same call identifier.

**Practice record only.** Initial inspection recorded 10 jobs in the backlog and a wait of 13 ms. The signed final inspection recorded 5 jobs in the backlog and a wait of 4 ms.

Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 7 6 3 4 9 9 | 0 3 2 5 4 0 | 0 1 0 2 2 1
2 | 0 0 4 7 1 1 | 6 2 6 6 5 6 | 2 0 0 0 0 2
3 | 8 9 1 4 5 5 | 7 0 0 1 3 4 | 2 0 1 1 0 1
4 | 8 6 2 6 9 6 | 6 2 7 2 5 7 | 2 2 2 1 0 2

Check all lines before closing the record. If the role order cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 13. Memory budget

The primary signal for this control is the free memory. Check whether a second job takes space reserved for the next prompt. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use. Reserve room for the largest input before accepting another job. Watch allocated bytes over the entire load and first request. A reading taken at rest can miss the peak.

**Practice record only.** Initial inspection recorded 9 jobs in the backlog and a wait of 19 ms. The signed final inspection recorded 7 jobs in the backlog and a wait of 10 ms.

Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 0 5 4 3 9 8 | 6 0 5 6 1 6 | 1 0 0 1 1 1
2 | 8 0 0 1 4 7 | 5 7 1 4 5 2 | 2 0 2 2 2 0
3 | 7 9 7 0 7 3 | 7 3 5 0 1 4 | 1 0 2 2 0 2
4 | 2 5 6 7 9 6 | 4 1 3 5 2 1 | 1 1 1 0 1 0

Check all lines before closing the record. If the free memory cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 14. Layer placement

The primary signal for this control is the device layer count. Check whether the last layer stays in host memory. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use. Match the number of layers assigned to the device with the total reported by the loader. Record mapped host pages separately and inspect the location of the main compute buffers.

**Production gate C.** Initial inspection recorded 16 jobs in the backlog and a wait of 8 ms. The signed final inspection recorded 12 jobs in the backlog and a wait of 4 ms.

Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 8 1 6 4 7 2 | 4 7 2 6 3 1 | 1 0 0 2 2 1
2 | 8 3 0 9 8 5 | 7 7 3 1 6 1 | 1 1 2 2 1 0
3 | 2 7 3 8 3 1 | 7 6 6 2 0 1 | 0 1 1 0 1 2
4 | 7 6 6 7 5 2 | 3 4 2 3 0 4 | 0 2 2 1 2 2

Check all lines before closing the record. If the device layer count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 15. Cache type

The primary signal for this control is the value format. Check whether the cache silently uses a wider data type. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use. Read the key and value types from the allocated cache. Check the byte count for a single position before filling the full window. Include any temporary conversion buffer in the peak.

**Practice record only.** Initial inspection recorded 25 jobs in the backlog and a wait of 8 ms. The signed final inspection recorded 9 jobs in the backlog and a wait of 5 ms.

Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 1 1 8 5 6 9 | 5 4 2 0 7 5 | 0 1 2 2 2 0
2 | 9 3 6 5 3 5 | 6 6 5 7 7 2 | 1 1 1 0 2 1
3 | 6 8 5 5 1 6 | 4 3 1 0 6 2 | 2 2 2 1 1 0
4 | 9 6 8 9 4 8 | 1 7 5 5 1 4 | 1 0 2 1 2 2

Check all lines before closing the record. If the value format cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 16. Graph capture

The primary signal for this control is the graph count. Check whether a change in input shape triggers a new graph. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use. Repeat the same shape twice before testing a different length. Count graph builds and updates separately. An update can take time even if the number of stored graphs stays fixed.

**Practice record only.** Initial inspection recorded 9 jobs in the backlog and a wait of 14 ms. The signed final inspection recorded 12 jobs in the backlog and a wait of 9 ms.

Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 0 4 7 4 1 7 | 1 4 5 2 3 7 | 1 2 0 1 0 2
2 | 5 0 8 6 8 6 | 4 0 0 0 1 2 | 0 0 0 0 0 2
3 | 8 1 7 9 7 4 | 3 7 7 5 7 5 | 2 0 2 0 0 0
4 | 4 3 2 9 5 5 | 5 0 0 3 5 1 | 0 2 2 0 0 2

Check all lines before closing the record. If the graph count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 17. Input blocks

The primary signal for this control is the block size. Check whether the last block is shorter than the valid remainder. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use. Use a document one token longer than a full block. Track the last input position through evaluation and verify that it appears in the history for the next request.

**Practice record only.** Initial inspection recorded 9 jobs in the backlog and a wait of 15 ms. The signed final inspection recorded 4 jobs in the backlog and a wait of 4 ms.

Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 5 5 4 7 9 6 | 7 7 6 2 5 5 | 1 2 1 0 1 0
2 | 0 9 5 8 2 8 | 0 6 6 2 7 0 | 0 2 2 0 2 0
3 | 6 9 2 5 5 5 | 5 4 5 4 6 0 | 2 0 1 2 2 1
4 | 5 9 4 2 0 2 | 7 2 2 2 6 5 | 0 0 2 1 0 0

Check all lines before closing the record. If the block size cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 18. Output checks

The primary signal for this control is the last token. Check whether a stop rule drops the final word. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Load one copy of the model and issue a short warm request. Wait until all device work from that request has finished. Take the next sample before sending the full document. Use the same device counter throughout the check. Record any host allocation separately so that a change in host use cannot be mistaken for a drop in device use. Place the test word immediately before a valid stop marker. Inspect the raw completion and the displayed version. Check whether the client has removed valid text along with the marker.

**Practice record only.** Initial inspection recorded 17 jobs in the backlog and a wait of 8 ms. The signed final inspection recorded 6 jobs in the backlog and a wait of 4 ms.

Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 2 7 1 9 2 1 | 5 3 5 4 7 0 | 1 1 1 2 1 0
2 | 6 1 0 7 4 2 | 2 7 0 1 0 7 | 2 0 1 2 0 2
3 | 9 2 0 1 0 0 | 5 0 0 4 1 2 | 1 0 1 1 0 0
4 | 3 6 9 5 7 4 | 2 7 2 1 7 7 | 2 1 2 2 2 1

Check all lines before closing the record. If the last token cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 19. Queue entry

The primary signal for this control is the arrival order. Check whether a retry takes the place of an older request. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background. Compare the order in which the server accepted jobs with the order in which it started work. Keep a link from each retry to its original position in the queue.

**Practice record only.** Initial inspection recorded 13 jobs in the backlog and a wait of 10 ms. The signed final inspection recorded 4 jobs in the backlog and a wait of 6 ms.

Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 3 9 8 1 7 7 | 3 0 0 0 1 3 | 2 1 1 0 1 2
2 | 0 0 8 6 0 9 | 7 1 0 4 6 0 | 2 1 2 2 1 2
3 | 3 9 2 1 8 1 | 7 4 5 7 3 2 | 2 2 0 0 0 2
4 | 1 2 8 2 0 9 | 7 1 4 2 0 2 | 0 0 1 0 1 0

Check all lines before closing the record. If the arrival order cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 20. Slot selection

The primary signal for this control is the slot index. Check whether two sessions claim the same slot. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background. Record the active slot before each request and again after completion. Test with two distinct first messages. Check the selected history against the session that supplied the new text.

**Production gate D.** Initial inspection recorded 10 jobs in the backlog and a wait of 17 ms. The signed final inspection recorded 7 jobs in the backlog and a wait of 8 ms.

Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 7 3 6 8 6 0 | 7 0 1 2 5 3 | 1 0 1 0 0 2
2 | 8 5 9 9 8 8 | 1 0 7 7 3 5 | 0 0 2 0 0 1
3 | 0 9 7 6 3 7 | 4 2 2 7 0 2 | 1 1 1 0 0 2
4 | 5 7 0 7 5 9 | 5 1 4 0 5 3 | 1 1 1 2 2 2

Check all lines before closing the record. If the slot index cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 21. Prefix reuse

The primary signal for this control is the prefix length. Check whether a clock field changes at the start of the prompt. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background. Find the first input token that differs between the two requests. Count the stored prefix before processing any new blocks. Keep a record of changes to tool order and time fields.

**Practice record only.** Initial inspection recorded 14 jobs in the backlog and a wait of 16 ms. The signed final inspection recorded 3 jobs in the backlog and a wait of 5 ms.

Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 2 3 1 6 5 5 | 7 5 5 1 4 2 | 1 0 0 0 2 0
2 | 4 2 3 7 7 1 | 7 3 3 5 0 5 | 0 1 2 2 0 1
3 | 6 7 5 3 3 0 | 2 5 5 7 2 5 | 0 0 2 2 2 1
4 | 0 5 8 4 1 7 | 1 4 5 5 0 4 | 2 0 2 1 2 1

Check all lines before closing the record. If the prefix length cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 22. Turn order

The primary signal for this control is the message count. Check whether an early reply is missing from the third turn. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background. Compare the received list with the original question and answer pairs. A matching number of messages is insufficient if an old answer has been replaced by a summary of the conversation.

**Practice record only.** Initial inspection recorded 14 jobs in the backlog and a wait of 8 ms. The signed final inspection recorded 13 jobs in the backlog and a wait of 5 ms.

Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 7 7 0 5 5 9 | 2 3 6 0 1 2 | 2 0 2 0 2 1
2 | 9 7 5 4 1 3 | 4 0 2 7 1 1 | 0 1 2 0 0 0
3 | 1 3 4 2 4 8 | 0 3 7 2 5 4 | 2 2 1 0 0 0
4 | 8 3 8 0 4 8 | 7 1 1 3 6 2 | 1 2 2 2 1 0

Check all lines before closing the record. If the message count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 23. Stream delivery

The primary signal for this control is the first text time. Check whether an empty event is counted as visible text. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background. Ignore events that carry only a role or a heartbeat. Keep separate times for first real content and first visible answer. Record how the client handles a call with no text.

**Practice record only.** Initial inspection recorded 22 jobs in the backlog and a wait of 17 ms. The signed final inspection recorded 8 jobs in the backlog and a wait of 6 ms.

Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 9 9 9 7 6 0 | 4 6 3 7 3 4 | 0 1 0 2 0 1
2 | 9 5 0 4 6 0 | 6 0 3 2 2 0 | 1 2 2 2 1 2
3 | 9 2 3 9 8 8 | 6 6 6 6 5 6 | 2 1 1 2 2 2
4 | 8 2 2 3 6 3 | 3 5 4 6 1 2 | 0 2 1 2 2 2

Check all lines before closing the record. If the first text time cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 24. Client limits

The primary signal for this control is the request deadline. Check whether the client stops while the server is still working. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Send a short question, a follow up and a correction in the same session. Retain the tool list even if the test needs no action. Keep the order of messages stable. Take the first reading when the client sends the question and the last when the final answer is available. Save a separate record for each call that runs in the background. Observe the server after the client closes the connection. Mark whether generation continued and whether a new attempt was sent. An abandoned request can hold a slot well past the deadline.

**Practice record only.** Initial inspection recorded 11 jobs in the backlog and a wait of 11 ms. The signed final inspection recorded 9 jobs in the backlog and a wait of 9 ms.

Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 7 2 3 9 1 6 | 3 4 2 1 7 0 | 2 0 2 2 0 1
2 | 8 7 2 0 9 0 | 1 6 2 6 5 4 | 2 0 0 0 2 2
3 | 9 6 1 1 4 7 | 2 2 2 2 6 2 | 1 2 2 0 0 1
4 | 3 3 6 9 9 9 | 1 1 0 3 3 4 | 1 0 0 2 0 0

Check all lines before closing the record. If the request deadline cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 25. Tool selection

The primary signal for this control is the tool name. Check whether the model selects a tool outside the approved set. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message. Compare each requested action with the list of tools visible at the start of the session. A printed request in the answer is text until the client dispatches the action.

**Practice record only.** Initial inspection recorded 16 jobs in the backlog and a wait of 6 ms. The signed final inspection recorded 7 jobs in the backlog and a wait of 10 ms.

Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 3 3 2 0 4 1 | 5 3 4 2 1 7 | 1 1 1 0 1 0
2 | 9 6 9 4 3 1 | 1 7 5 7 4 7 | 0 1 1 1 0 2
3 | 1 9 9 3 4 7 | 3 4 3 4 7 6 | 0 1 0 2 1 1
4 | 7 9 9 9 3 6 | 5 2 4 3 0 1 | 0 2 0 0 1 1

Check all lines before closing the record. If the tool name cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 26. Result delivery

The primary signal for this control is the call number. Check whether a late tool result is attached to a new call. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message. Use two calls with distinct short results. Delay the first response until the second arrives. Check the returned identifiers and the order of the messages presented to the model.

**Practice record only.** Initial inspection recorded 29 jobs in the backlog and a wait of 18 ms. The signed final inspection recorded 8 jobs in the backlog and a wait of 7 ms.

Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 2 8 0 9 2 2 | 6 2 2 7 0 5 | 1 1 0 0 1 2
2 | 7 7 0 4 5 5 | 5 4 7 7 3 4 | 0 2 0 2 1 2
3 | 3 2 7 9 7 3 | 4 1 4 4 1 6 | 2 2 2 2 1 2
4 | 2 9 4 3 1 9 | 0 0 5 5 7 1 | 2 1 2 1 2 2

Check all lines before closing the record. If the call number cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 27. Test execution

The primary signal for this control is the test count. Check whether the test command reports success with no tests. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message. Run the original tests from an independent copy. Count failures and skipped cases separately. Confirm that the new test fails on the previous implementation with an assertion about its behavior.

**Production gate E.** Initial inspection recorded 21 jobs in the backlog and a wait of 12 ms. The signed final inspection recorded 11 jobs in the backlog and a wait of 6 ms.

Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 5 3 3 0 8 1 | 1 0 6 0 0 2 | 2 1 2 2 0 2
2 | 3 6 9 1 5 9 | 4 2 2 3 7 7 | 2 0 0 1 0 1
3 | 0 8 0 5 2 1 | 3 3 6 4 4 2 | 0 2 1 1 0 2
4 | 0 2 6 1 7 1 | 0 4 3 7 7 6 | 0 0 1 0 2 0

Check all lines before closing the record. If the test count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 28. File changes

The primary signal for this control is the change count. Check whether a tool writes the result into the input copy. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message. Compare the directory tree with a clean copy after the session closes. Include hidden files in the comparison. Check every new path before reading the result or accepting a change.

**Practice record only.** Initial inspection recorded 7 jobs in the backlog and a wait of 12 ms. The signed final inspection recorded 11 jobs in the backlog and a wait of 3 ms.

Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 8 6 0 3 5 7 | 7 5 0 6 5 7 | 2 1 2 1 1 1
2 | 1 3 9 7 5 8 | 0 2 5 1 1 7 | 0 1 0 1 2 0
3 | 1 6 7 7 3 0 | 6 4 1 4 2 1 | 0 2 1 1 1 2
4 | 8 2 5 6 8 6 | 3 0 6 4 7 7 | 2 1 1 0 1 2

Check all lines before closing the record. If the change count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 29. Task recovery

The primary signal for this control is the retry count. Check whether the client repeats an edit after a lost reply. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message. Repeat a small edit after a simulated interruption. Check the final file for two copies of the same change. Match the recovered task with the last confirmed write on disk.

**Practice record only.** Initial inspection recorded 7 jobs in the backlog and a wait of 16 ms. The signed final inspection recorded 10 jobs in the backlog and a wait of 9 ms.

Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 6 6 9 5 1 2 | 5 1 3 2 3 7 | 2 2 1 1 2 2
2 | 8 8 0 7 8 6 | 3 2 5 1 5 7 | 0 2 1 0 1 1
3 | 4 8 5 2 0 1 | 0 4 0 5 1 3 | 1 2 0 0 0 0
4 | 7 8 5 2 6 2 | 4 7 5 0 3 2 | 2 1 0 0 2 2

Check all lines before closing the record. If the retry count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 30. Session close

The primary signal for this control is the last event time. Check whether a title request starts after the answer is visible. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Use a new copy of the test project for each attempt. Mark the input files before opening the client. After each tool call, compare the result received by the model with the change on disk. A displayed plan does not count as an action. Save the exit status and the actual test count before accepting a success message. Wait through the agreed quiet period before stopping the service. Count extra requests even if their replies were never displayed. Keep their input and output totals separate from the main task.

**Practice record only.** Initial inspection recorded 15 jobs in the backlog and a wait of 12 ms. The signed final inspection recorded 7 jobs in the backlog and a wait of 9 ms.

Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 3 7 8 6 3 7 | 1 5 3 5 5 3 | 2 0 2 1 2 2
2 | 2 2 6 1 3 9 | 7 3 0 7 6 3 | 1 1 2 0 1 0
3 | 1 8 8 5 9 4 | 7 7 2 5 0 7 | 1 2 0 1 0 2
4 | 7 3 0 8 4 6 | 4 4 6 6 7 7 | 1 0 2 2 0 2

Check all lines before closing the record. If the last event time cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 31. Queue drain

The primary signal for this control is the open job count. Check whether a worker still owns an unfinished job. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete. Compare accepted jobs with final replies and cancellations. A queue can appear empty while workers still have active requests. Wait for both the queue and the active set to clear.

**Practice record only.** Initial inspection recorded 12 jobs in the backlog and a wait of 13 ms. The signed final inspection recorded 14 jobs in the backlog and a wait of 6 ms.

Keep the complete record through the next idle window. A background check may begin after the client appears to have finished. Link any extra work to the original session and keep its cost visible in the service record. Do not subtract an estimated delay from the elapsed time of the task. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 3 7 1 7 5 9 | 4 1 1 1 5 3 | 0 2 2 0 1 0
2 | 4 0 3 4 7 5 | 2 4 1 5 6 5 | 1 1 2 2 1 2
3 | 4 0 1 1 3 1 | 7 0 2 1 0 2 | 0 0 0 2 1 2
4 | 3 5 4 8 7 0 | 6 2 7 6 4 7 | 0 1 1 2 1 2

Check all lines before closing the record. If the open job count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.

## 32. Snapshot check

The primary signal for this control is the snapshot size. Check whether the saved state omits the last accepted change. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete. Open a copy of the saved state in a new process. Confirm that the last accepted change is present. A matching file size alone cannot establish that the contents are current.

**Practice record only.** Initial inspection recorded 9 jobs in the backlog and a wait of 18 ms. The signed final inspection recorded 12 jobs in the backlog and a wait of 3 ms.

Compare the first and last minute of the test. A stable average can hide a short failure near the start. Keep the peak, the time of the peak and the number of requests still in flight. If an interval has no completed requests, mark the rate as unknown and retain the interval in the elapsed time. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 6 4 3 8 7 6 | 4 2 3 5 7 4 | 0 0 2 1 1 0
2 | 6 7 3 0 9 8 | 4 4 5 0 2 3 | 2 1 0 2 0 2
3 | 8 1 4 8 8 3 | 4 1 5 0 1 1 | 0 1 0 0 2 2
4 | 2 1 1 5 1 5 | 1 2 4 5 4 7 | 2 0 2 2 2 2

Check all lines before closing the record. If the snapshot size cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 4 weeks after the check closes.

## 33. Standby start

The primary signal for this control is the ready time. Check whether the spare process reports ready before loading weights. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete. Send a real short query after the ready signal. Check that the reply came from the spare process. Save the time between the ready signal and the first successful response.

**Practice record only.** Initial inspection recorded 28 jobs in the backlog and a wait of 14 ms. The signed final inspection recorded 9 jobs in the backlog and a wait of 3 ms.

Perform the second check in reverse order. Start each pass from a fresh process with equal warm work. Use the same input bytes for the matching pair. A later pass can benefit from warm pages even when the process is new. Label the first pass so that the effect can be reviewed without guessing the order. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 2 6 6 6 2 1 | 0 3 0 2 7 0 | 0 2 0 0 1 0
2 | 0 9 8 1 2 1 | 4 7 5 5 7 0 | 1 0 0 1 2 1
3 | 0 0 6 8 7 2 | 0 7 7 2 5 0 | 1 1 2 1 2 2
4 | 6 1 9 4 7 9 | 6 3 1 4 1 2 | 0 1 0 0 0 0

Check all lines before closing the record. If the ready time cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 5 weeks after the check closes.

## 34. Traffic transfer

The primary signal for this control is the route count. Check whether both builds receive the same live request. Use the green queue for this full inspection cycle. Only the shift running the test may close its record.

Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete. Use one request with a unique test number and inspect the records of both builds. Match the number to exactly one completed reply before sending the next group of requests.

**Practice record only.** Initial inspection recorded 14 jobs in the backlog and a wait of 12 ms. The signed final inspection recorded 11 jobs in the backlog and a wait of 10 ms.

Read the independent counter before looking at the summary panel. Compare units and rounding before opening an incident. Where the panel updates less often than the device counter, keep both sample periods. A panel that has yet to refresh is weak evidence for a pause. Look for a matching gap in the service record. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 4 4 8 1 3 9 | 1 2 7 6 3 1 | 2 2 1 2 2 2
2 | 3 8 5 1 9 9 | 2 1 0 3 3 6 | 0 1 2 1 0 2
3 | 0 1 9 2 4 4 | 3 0 2 1 0 6 | 2 2 1 2 2 1
4 | 6 8 1 8 3 2 | 3 6 4 6 3 5 | 1 0 0 2 2 0

Check all lines before closing the record. If the route count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 6 weeks after the check closes.

## 35. Return path

The primary signal for this control is the restore time. Check whether the return route still targets the candidate build. Use the gold queue for this full inspection cycle. Only the shift running the test may close its record.

Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete. Move a test job back to the previous build. Read its version from the serving process and check the active route again after the client has opened a fresh connection.

**Production gate F.** Initial inspection recorded 7 jobs in the backlog and a wait of 9 ms. The signed final inspection recorded 3 jobs in the backlog and a wait of 5 ms.

Test the return path with a spare queue and a copy of the last accepted input. Preserve the original key on the copy and give the replay a separate run number. The ledger must show one accepted result for the original job. A successful replay does not cancel a failed attempt or change its original status. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 7 6 1 5 5 6 | 6 6 4 3 1 4 | 1 0 0 2 0 1
2 | 7 6 6 3 3 5 | 7 2 7 4 0 6 | 1 0 1 1 0 2
3 | 9 8 3 1 1 2 | 0 2 3 4 7 4 | 0 1 1 2 0 1
4 | 6 2 9 4 1 0 | 4 0 5 0 0 0 | 1 1 1 1 0 0

Check all lines before closing the record. If the restore time cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 2 weeks after the check closes.

## 36. Evidence review

The primary signal for this control is the record count. Check whether a failed attempt is missing from the final ledger. Use the blue queue for this full inspection cycle. Only the shift running the test may close its record.

Keep the current build ready until the new route has passed the read test. Close the queue to new work before moving any state. Save the last accepted job number on both sides of the transfer. Use that number to locate work that may have crossed the boundary twice. Open the queue only after the independent check is complete. Join the attempt ledger with the service records by test number. Retain each failed request with its original ending. Flag any missing evidence for review before issuing the release decision.

**Practice record only.** Initial inspection recorded 16 jobs in the backlog and a wait of 10 ms. The signed final inspection recorded 4 jobs in the backlog and a wait of 11 ms.

Use one clock for both ends of a measured interval. If the second observation comes from another machine, keep it as a separate event. Join the records by job number. The delay between two independent clocks can be larger than the effect under review, even when both displays agree to the nearest second. The following dry run covers this control. The three groups on each line are ready, busy and late.

Run | Ready | Busy | Late
--- | --- | --- | ---
1 | 6 9 0 4 3 2 | 2 4 3 1 3 5 | 1 1 1 2 2 0
2 | 0 9 3 1 8 4 | 5 5 0 6 4 0 | 0 0 0 0 0 1
3 | 1 0 1 1 8 4 | 3 3 6 2 6 0 | 2 2 0 0 1 2
4 | 0 1 7 3 2 2 | 1 2 4 4 1 7 | 1 2 2 2 1 2

Check all lines before closing the record. If the record count cannot be confirmed, keep the record open. Send the next shift the two readings and the section number. Keep the original trace for 3 weeks after the check closes.
