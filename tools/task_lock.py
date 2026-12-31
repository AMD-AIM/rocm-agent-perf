#!/usr/bin/env python3
"""Emit a complete content manifest for release review. Does not edit the lock."""

import hashlib
import json
from pathlib import Path

TASK_ROOT = Path(__file__).resolve().parents[1] / "tasks"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(root=TASK_ROOT):
    paths = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_symlink():
            raise ValueError("linked task input")
        if p.is_dir() or rel.as_posix() in {"tasks.lock.json", "README.md"} or "__pycache__" in rel.parts:
            continue
        if not p.is_file():
            raise ValueError("invalid task file")
        paths[rel.as_posix()] = digest(p)
    return {"schema_version": 1, "algorithm": "sha256", "files": paths}


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2, sort_keys=True))
