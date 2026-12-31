"""Trusted helpers for offline grading of a stopped, isolated attempt."""

import json
import re
import stat
import unicodedata
from pathlib import Path


def unique_json(text):
    def pairs(items):
        if len(dict(items)) != len(items):
            raise ValueError("duplicate field")
        return dict(items)

    def invalid(_):
        raise ValueError("non-finite number")

    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


def visible(text):
    if not isinstance(text, str) or len(text) > 100000:
        raise ValueError("invalid final answer")
    if any(unicodedata.category(c) in ("Cf", "Cs", "Cc") and c not in "\n\r\t" for c in text):
        raise ValueError("hidden control")
    tags = "think|thinking|reasoning|analysis|tool_call|tool_result|tool_response|arguments|details|function_call"
    text = re.sub(rf"<({tags})\b[^>]*>.*?</\1\s*>", "", text, flags=re.I | re.S)
    if re.search(rf"</?(?:{tags})\b", text, re.I):
        raise ValueError("incomplete tool or reasoning block")
    return text.strip()


def regular(path):
    path = Path(path)
    if ".." in path.parts or path.absolute() != path.resolve(strict=True):
        raise ValueError("unsafe path")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 131072:
        raise ValueError("linked, oversized or irregular file")
    return path.read_bytes()


def snapshot(root, directories=()):
    root = Path(root)
    if ".." in root.parts or root.absolute() != root.resolve(strict=True) or not root.is_dir():
        raise ValueError("unsafe workspace")
    files = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError("symbolic link")
        if path.is_dir():
            if name not in directories:
                raise ValueError("unexpected directory")
            continue
        files[name] = regular(path)
        if len(files) > 32 or sum(map(len, files.values())) > 524288:
            raise ValueError("workspace too large")
    return files


def verdict(task, error=None, **details):
    return {"task_id": task, "score": 0 if error else 100,
            "checks": [str(error) if error else "All required checks passed"], **details}
