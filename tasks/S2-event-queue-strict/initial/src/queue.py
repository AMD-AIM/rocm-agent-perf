"""Resolve state transitions in arrival order."""
def transition(previous, row):
    attempt, seq, kind = row["attempt"], row["seq"], row["kind"]
    if previous is None:
        return (attempt, seq, "active") if kind == "start" else None
    old_attempt, watermark, status = previous
    if seq <= watermark:
        return None
    if kind == "start":
        if status == "cancelled" and attempt > old_attempt:
            return (attempt, seq, "active")
        return None
    if attempt != old_attempt:
        return None
    if kind in ("cancel", "done"):
        return (attempt, seq, "cancelled" if kind == "cancel" else "succeeded")
    return None
