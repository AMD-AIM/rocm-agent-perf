"""Count final text locally without fetching models or adding template tokens."""

import json
import unicodedata
from functools import lru_cache


def local_encoder(path):
    try:
        from tokenizers import Tokenizer
    except ImportError:
        return byte_bpe(json.loads(path.read_bytes()))
    tokenizer = Tokenizer.from_file(str(path))
    return lambda text: tokenizer.encode(text, add_special_tokens=False).ids


def byte_bpe(config):
    """Offline fallback for the four byte-level BPE files. Requires regex for Unicode splits."""
    import regex

    model = config["model"]
    norm = (config.get("normalizer") or {}).get("type")
    steps = config["pre_tokenizer"]["pretokenizers"]
    last = steps[-1]
    if (model["type"] != "BPE" or model.get("dropout") or norm not in (None, "NFC")
            or last["type"] != "ByteLevel" or last["use_regex"] or last["add_prefix_space"]
            or any(s["type"] != "Split" or s["behavior"] != "Isolated" or s["invert"]
                   for s in steps[:-1])):
        raise ValueError("Unsupported tokenizer configuration")
    splits = [regex.compile("(" + s["pattern"]["Regex"] + ")") for s in steps[:-1]]
    added = config["added_tokens"]
    if any(t["lstrip"] or t["rstrip"] or t["single_word"] for t in added):
        raise ValueError("Unsupported added token matching")
    special = {t["content"]: t["id"] for t in added}
    markers = regex.compile("(" + "|".join(map(regex.escape, sorted(special, key=len, reverse=True))) + ")")
    raw = set(range(33, 127)) | set(range(161, 173)) | set(range(174, 256))
    extra = iter(range(256, 512))
    alphabet = [chr(i if i in raw else next(extra)) for i in range(256)]
    vocab = model["vocab"]
    ranks = {tuple(m.split(" ") if isinstance(m, str) else m): i
             for i, m in enumerate(model["merges"])}

    @lru_cache(maxsize=8192)
    def encode_piece(piece):
        word = "".join(alphabet[b] for b in piece.encode("utf-8"))
        if model.get("ignore_merges") and word in vocab:
            return (vocab[word],)
        parts = list(word)
        while len(parts) > 1:
            pair = min(zip(parts, parts[1:]), key=lambda p: ranks.get(p, len(ranks)))
            if pair not in ranks:
                break
            result = []
            i = 0
            while i < len(parts):
                if parts[i] == pair[0] and i + 1 < len(parts) and parts[i+1] == pair[1]:
                    result.append("".join(pair))
                    i += 2
                else:
                    result.append(parts[i])
                    i += 1
            parts = result
        return tuple(vocab[p] for p in parts)

    def encode(text):
        ids = []
        for block in markers.split(text):
            if block in special:
                ids.append(special[block])
                continue
            parts = [unicodedata.normalize(norm, block) if norm else block]
            for split in splits:
                parts = [part for p in parts for part in split.split(p) if part]
            for piece in parts:
                ids.extend(encode_piece(piece))
        return ids

    return encode
