# BatchKit 事件统计

运行 Python 标准库单测即可复现。无需网络和安装依赖。

`python3 -m unittest discover -s tests -v`

入口为 report(events)，参数是按到达顺序排列的事件字典列表。每个事件含 event_id、job_id、attempt、seq、kind。返回 started、cancelled、succeeded、active 四项整数计数，调用之间不共享状态。输入格式有效。

- 按到达顺序处理。相同 event_id 全局仅处理首次出现的记录，即使首次记录无效也视为见过。
- 每个任务的首个 start 开启一次尝试。attempt 为正整数，可跳号。重试只能在前次取消后以更高 attempt 的 start 开启。成功后任务关闭，不再重启。不同任务独立。
- 每次尝试的 seq 独立，从任意非负数开始。同一尝试仅接受比上一次有效状态变更更大的 seq。重复 start 及其他无效事件不更新水位。
- 仅当前活动尝试可接收 cancel 或 done，分别表示取消或成功。一旦终结，任何迟到的终结事件都无效。不同 event_id 也不能二次计数。
- started、cancelled 和 succeeded 统计有效的尝试开始、取消和成功次数。active 统计最终仍处于活动中的任务数。
