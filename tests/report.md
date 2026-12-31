## Ledger

East 1245 1135 110 91.16%
West 1185 964 221 81.35%
South 1030 906 124 87.96%
Total 3460 3005 455 86.85%
Excluded D04 D08 D12
Priority West

## Trends

East 89.48% 93.16%
West 78.83% 86.02%
South 86.02% 89.27%

The cluster finished a larger share of its jobs on time in the late periods. All three zones moved in the same direction, although they started at different levels and handled very different loads. East led the group in the early window and kept its lead through the end of the review. West made the largest gain but still finished behind the other zones. South occupied the middle position in both windows. This ordering gives the operations team a useful place to start when deciding where a small trial could help the most.

East handled the largest total volume and recorded the fewest late jobs. Its second period was weaker than its first, followed by a recovery that held through the final period. The largest batch in the late window also had the best on-time share there. That matters because its impact on the combined result exceeds the impact of the smaller batch. Giving every batch an equal vote would understate the share of jobs that met their deadline during the recovery.

West deserves a closer look at the distribution of work. Its second batch of valid work was much larger than its first and included a substantial share of the missed deadlines for the entire cluster. That concentration makes the early result particularly sensitive to the conditions in a single period. The final period looks encouraging, but the team processed relatively few jobs then. A shift with a light queue may provide little evidence about what happens when a large group of jobs arrives together.

South took on more work in the late window and improved its overall rate even as its raw count of late jobs rose. The distinction is useful for planning. The proportion tells us how often a job met its deadline, while the count tells us how many jobs may need follow up. A shift lead planning recovery capacity should keep both measures in view. A better rate alone does not guarantee a smaller recovery queue.

At cluster level, a second effect comes from where the work landed. A larger share of the late workload went to teams that already had stronger results. To estimate the size of this effect, the planning team could apply each early zone rate to the later mix of jobs. The difference between that estimate and the observed result would help separate a change in volume from a change within each zone.

## Exceptions

The ledger excludes every void entry from both the job count and the on-time count. Each exclusion affects the result in a different way. D04 shows many jobs in East and very few timely completions in relation to that volume. Including it would pull the early result down sharply and could make East appear to need urgent intervention. It would also give that zone much more influence over the combined rate. A review based on that mix would direct attention away from verified work elsewhere.

D08 has the opposite effect. Every job in this West batch appears to have finished on time. Treating the record as valid would inflate the early rate and conceal part of the decline in the large valid batch from the same period. A reviewer looking only at the resulting average might conclude that the current process can already handle a surge. The operations team should preserve the status history so a later review can establish why the entry was withdrawn.

D12 would introduce a large volume of missed deadlines into the late South window. The apparent deterioration could prompt an unnecessary transfer of resources just as the valid records show improvement. The source does not establish whether any of these entries represents a duplicate, a failed import or a cancelled run. Those are hypotheses for the data team to test against a separate change record.

The file cannot explain which part of a job consumed the available time. It gives no arrival times, queue depth, service duration or information about the mix of work. A batch of expensive requests could place very different demands on the same equipment. The team should resist assigning a cause to the observed gap until it can join job events to an independent record of available capacity.

There is also a risk that a withdrawn batch was entered again under another identifier. Counting both versions would give the same work extra weight. Check the import history against the source job list and link each replacement to its original entry. If a replacement changes the set of valid jobs, issue a new version of the ledger with a clear account of which periods changed. Keep the previous report available so that decisions made from the earlier figures can still be explained.

## Actions

West should receive the first controlled trial. Begin by recording when each job enters the queue, when work starts and when the result becomes available. Capture the deadline as it stood at admission. These events allow the shift lead to separate waiting for capacity from time spent in service. They also make it possible to verify that a change in the reported rate reflects earlier delivery under the same commitment.

Test a small reserve of worker time for jobs that have waited longest. Use the existing queue policy as the control. Assign comparable groups of incoming jobs to each policy before inspecting their outcomes. Keep total worker capacity fixed across the groups and rotate the assignment across shifts. Include periods of heavy demand and quieter intervals so the review can detect a policy that helps only when the queue is nearly empty.

Use the weighted share of timely jobs as the primary measure. Calculate it independently for each policy from the underlying valid counts. Also check the number of late jobs, the longest wait and the amount of work still open at the end of each shift. A policy that delays difficult jobs beyond the observation window could improve the displayed result while creating a backlog for the next team.

Set the observation window and criteria for stopping before the trial starts. If the oldest jobs begin to wait longer or other queues lose capacity, restore the previous allocation and keep the affected run in the review. Ask a separate shift to repeat the comparison using the saved assignment rules. Give that shift the complete ledger, including exclusions and open jobs, so it can reconcile the totals without relying on a dashboard.

Publish the results for each demand band alongside the overall figures. For each band, show how many jobs entered the queue and how many completed before the deadline. A reviewer can then see whether the most difficult shifts benefited and whether the groups received a comparable mix of requests.

Finally, compare the verified change with the cost of holding worker time in reserve. If the improvement persists during busy periods and the safeguards hold, expand the trial gradually. Otherwise retain the current policy and investigate whether service duration or arrival patterns explain more of the missed deadlines. Share the result with East and South before making any change to the rest of the cluster.
