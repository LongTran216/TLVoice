"""Validated portable splitter proportions (not physical screen pixels)."""
import json

def valid_splitter_sizes(sizes, count, maximum=100000):
    return (isinstance(sizes, (tuple, list)) and len(sizes) == count
            and all(type(n) is int and 1 <= n <= maximum for n in sizes))

DEFAULT_SIZES = (260, 760, 300)

def encode_splitter_sizes(sizes):
    if not valid_splitter_sizes(sizes, 3):
        return None
    return json.dumps(list(sizes),separators=(",",":"))

def decode_splitter_sizes(raw):
    if not isinstance(raw,str) or len(raw)>100:
        return list(DEFAULT_SIZES)
    try:
        sizes=json.loads(raw)
    except (ValueError,TypeError):
        return list(DEFAULT_SIZES)
    return sizes if encode_splitter_sizes(sizes) is not None else list(DEFAULT_SIZES)
