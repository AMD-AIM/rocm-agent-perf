#!/usr/bin/env python3
"""Grade one captured English report with the tested model's local tokenizer."""

import argparse
import csv
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT.parent), str(ROOT)]
from grading import regular, snapshot, verdict, visible
from token_count import local_encoder

ZONES = ("East", "West", "South")
HEADINGS = ("Ledger", "Trends", "Exceptions", "Actions")
WORD = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")


def totals(rows):
    jobs = sum(int(r["jobs"]) for r in rows)
    on_time = sum(int(r["on_time"]) for r in rows)
    rate = (Decimal(on_time) * 100 / jobs).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    return jobs, on_time, jobs - on_time, rate


def reference():
    with (ROOT / "workspace/batches.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    excluded = sorted(r["batch"] for r in rows if r["status"] == "void")
    valid = [r for r in rows if r["status"] == "valid"]
    ledger, trends, rates = [], [], {}
    for zone in (*ZONES, "Total"):
        group = [r for r in valid if zone == "Total" or r["zone"] == zone]
        jobs, on_time, late, rate = totals(group)
        ledger.append(f"{zone} {jobs} {on_time} {late} {rate}%")
        if zone in ZONES:
            rates[zone] = rate
            early = totals([r for r in group if int(r["period"]) <= 2])[-1]
            last = totals([r for r in group if int(r["period"]) > 2])[-1]
            trends.append(f"{zone} {early}% {last}%")
    priority = min(rates, key=rates.get)
    ledger.extend(["Excluded " + " ".join(excluded), "Priority " + priority])
    return ledger, trends, excluded, priority


def extract(raw):
    text = visible(raw)
    wrapper = re.fullmatch(r"```(?:md|markdown|text)?\s*\n(.*)\n```", text, re.S | re.I)
    if wrapper:
        text = wrapper[1]
    text = re.sub(r"```.*?```|<!--.*?-->", "", text, flags=re.S)
    if re.search(r'```|[<>]|!\[|"(?:arguments|tool_calls|role|function)"\s*:', text):
        raise ValueError("markup or tool payload")
    seen, lines = set(), []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if re.search(r"\bbatch\s*[,|]|\bD\d+\s*[,|\s]+\d+\s*[,|\s]+(?:East|South|West)\b", line, re.I):
            raise ValueError("raw table")
        if line.startswith("#") or re.match(r"^(?:East|West|South|Total) \d|^(?:Excluded|Priority) ", line):
            lines.append(line)
            continue
        keep = []
        for sentence in re.split(r"(?<=[.?!])\s+", line):
            words = WORD.findall(sentence.lower())
            sig = " ".join(words)
            if len(words) > 5 and sig in seen:
                raise ValueError("duplicate sentence")
            seen.add(sig)
            keep.append(sentence)
        lines.append(" ".join(keep))
    return "\n".join(lines)


def check(raw, encoder):
    text = extract(raw)
    sections = {}
    for line in text.splitlines():
        if line.startswith("#"):
            if len(sections) == 4 or line != "## " + HEADINGS[len(sections)]:
                raise ValueError("unexpected heading")
            sections[line[3:]] = []
        elif not sections:
            raise ValueError("report must start with Ledger")
        else:
            sections[next(reversed(sections))].append(line)
    if tuple(sections) != HEADINGS:
        raise ValueError("four sections required")
    ledger, trends, excluded, low = reference()
    if sections["Ledger"] != ledger or sections["Trends"][:3] != trends:
        raise ValueError("weighted counts, rates, exclusions, priority or trend table")
    analysis = [" ".join(lines) for lines in
                (sections["Trends"][3:], sections["Exceptions"], sections["Actions"])]
    body = " ".join(analysis)
    if re.search(r"\d|%|[|_{}]", re.sub(r"\bD\d{2}\b", "", body)):
        raise ValueError("keep quantitative claims in the checked rows")
    words = WORD.findall(body.lower())
    if not 950 <= len(words) <= 1200:
        raise ValueError("effective prose length")
    if len(set(words)) < 140 or re.search(r"(.)\1{9,}", body):
        raise ValueError("filler")
    chunks = [tuple(words[i:i+9]) for i in range(len(words)-8)]
    if len(set(chunks)) < 0.96 * len(chunks):
        raise ValueError("repeated passages")
    for section in analysis:
        tokens = WORD.findall(section.lower())
        if len(tokens) < 180 or len(set(tokens)) < 55:
            raise ValueError("thin section")
    trend, exc, action = analysis
    if (not all(re.search(rf"\b{z}\b", trend) for z in ZONES)
            or not all(re.search(p, trend, re.I) for p in ("early|first", "late|last", "on.time", "volume|jobs"))):
        raise ValueError("missing period comparison")
    if (set(re.findall(r"\bD\d+\b", body)) != set(excluded)
            or any(code not in exc for code in excluded) or "void" not in exc.lower()
            or not re.search(r"cannot|unknown|no evidence|uncertain|hypothes|does not (?:show|prove|establish)", exc, re.I)):
        raise ValueError("exceptions or uncertainty missing")
    first = re.search(r"\b(East|West|South)\b", action)
    if (not first or first[0] != low
            or not all(re.search(p, action, re.I) for p in ("control|comparison", "verify|retest|check", "rate|share"))):
        raise ValueError("missing priority or validation plan")
    for other in set(ZONES) - {low}:
        if re.search(rf"(?:priority|prioritize|start with|focus on)\s+(?:is\s+)?{other}\b|"
                     rf"\b{other} (?:has|is|had) the (?:lowest|worst|priority)", body, re.I):
            raise ValueError("contradictory priority")
    if encoder is None:
        return dict(status="pending_tokenizer", score=0, words=len(words))
    n = len(encoder(text))
    if not 1350 <= n <= 1650:
        raise ValueError(f"effective report length {n} tokens")
    return dict(status="graded", words=len(words), body_tokens=n)


def grade(workspace, answer=None, tokenizer=None):
    try:
        files = snapshot(workspace)
        raw = regular(answer) if answer else files.pop("triage_report.md")
        if files != snapshot(ROOT / "workspace"):
            raise ValueError("CSV or workspace changed")
        result = check(raw.decode(), local_encoder(tokenizer) if tokenizer else None)
        if result["status"] == "pending_tokenizer":
            return verdict(ROOT.name, "local tokenizer required", **result)
        return verdict(ROOT.name, **result)
    except (KeyError, TypeError, OSError, ValueError, RuntimeError, ImportError) as exc:
        return verdict(ROOT.name, exc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--answer", type=Path, help="trusted capture of the final response")
    parser.add_argument("--tokenizer", type=Path, help="trusted local tokenizer JSON from the tested model")
    args = parser.parse_args()
    print(json.dumps(grade(args.workspace, args.answer, args.tokenizer)))
