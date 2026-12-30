from .counters import report

def render(events):
    counts = report(events)
    return " ".join(f"{key}={counts[key]}" for key in sorted(counts))
