"""Count transitions across a batch."""
from .queue import transition

def report(events):
    states = {}
    seen = set()
    totals = dict(started=0, cancelled=0, succeeded=0, active=0)
    for row in events:
        event_id, job = row["event_id"], row["job_id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        state = transition(states.get(job), row)
        if state is None:
            continue
        states[job] = state
        if state[2] == "active":
            totals["started"] += 1
            totals["active"] += 1
        else:
            totals[state[2]] += 1
            if state[2] == "succeeded":
                totals["active"] -= 1
    return totals
