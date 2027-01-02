"""Local canonical QA receipt packet. This is not a database or approval gate."""
from __future__ import annotations
import hashlib
import json
import math
from decimal import Decimal, InvalidOperation

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 10_000
MAX_DEPTH = 18
MAX_NODES = 500_000
MAX_KEYS = 128
MAX_STRING = 65_536
MAX_INT = 2**53 - 1


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def _bad_constant(_):
    raise ValueError("non-finite JSON constant")


def _float(token):
    # Reject precision collapse (including underflow), not normal lexical variants.
    if len(token) > 128:
        raise ValueError("numeric spelling exceeds bounds")
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("non-finite float")
    try:
        if Decimal(token) != Decimal(repr(value)):
            raise ValueError("ambiguous numeric precision")
    except InvalidOperation as exc:
        raise ValueError("invalid numeric precision") from exc
    return value


def _verify_tree(root):
    stack = [(root, 0)]
    count = 0
    while stack:
        value, depth = stack.pop()
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError("tree exceeds bounds")
        if value is None or type(value) is bool:
            continue
        if type(value) is str:
            if len(value) > MAX_STRING:
                raise ValueError("string exceeds bounds")
            try:
                value.encode("utf-8", errors="strict")
            except UnicodeError as exc:
                raise ValueError("invalid Unicode scalar") from exc
        elif type(value) is int:
            if abs(value) > MAX_INT:
                raise ValueError("integer outside safe range")
        elif type(value) is float:
            if not math.isfinite(value):
                raise ValueError("non-finite float")
        elif type(value) is list:
            if len(value) > MAX_ROWS:
                raise ValueError("array exceeds bounds")
            stack.extend((v, depth + 1) for v in value)
        elif type(value) is dict:
            if len(value) > MAX_KEYS:
                raise ValueError("object too wide")
            for key, v in value.items():
                if type(key) is not str:
                    raise ValueError("non-string key")
                stack.append((key, depth + 1))
                stack.append((v, depth + 1))
        else:
            raise ValueError("non-JSON value")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _parse(blob):
    # bytes only, never object coercion, no decoding hooks from callers
    if type(blob) is not bytes or not 0 < len(blob) <= MAX_BYTES:
        raise ValueError("invalid byte input")
    try:
        value = json.loads(blob.decode("utf-8", errors="strict"),
                           object_pairs_hook=_pairs, parse_constant=_bad_constant, parse_float=_float)
    except (UnicodeError, RecursionError, OverflowError, json.JSONDecodeError) as exc:
        raise ValueError("invalid JSON") from exc
    _verify_tree(value)
    return value


def _rows(blob):
    rows = _parse(blob)
    if type(rows) is not list or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError("receipt list required")
    if any(type(row) is not dict or not row for row in rows):
        raise ValueError("nonempty receipt object required")
    encoded = canonical(rows)
    if len(encoded) > MAX_BYTES:
        raise ValueError("canonical rows exceed bounds")
    return rows, encoded


def _column(values):
    unique, ids, lookup = [], [], {}
    for value in values:
        encoded = canonical(value)
        if encoded not in lookup:
            lookup[encoded] = len(unique)
            unique.append(value)
        ids.append(lookup[encoded])
    direct = {"values": values}
    dictionary = {"dictionary": unique, "ids": ids}
    return dictionary if len(canonical(dictionary)) < len(canonical(direct)) else direct


def _encode(rows, source):
    by_keyset, groups, order = {}, [], []
    for row in rows:
        ks = tuple(sorted(row))
        if ks not in by_keyset:
            by_keyset[ks] = len(groups)
            groups.append({"keys": list(ks), "rows": []})
        gi = by_keyset[ks]
        groups[gi]["rows"].append(row)
        order.append(gi)
    compact = []
    for g in groups:
        keys, items = g["keys"], g["rows"]
        compact.append({"keys": keys, "count": len(items),
                        "columns": [_column([r[k] for r in items]) for k in keys]})
    result = canonical({"schema": "dot-evidence-packet-v1", "count": len(rows),
                        "source_sha256": _sha(source), "groups": compact, "order": order})
    if len(result) > MAX_BYTES:
        raise ValueError("packet exceeds byte bound")
    # Encoding must not create a packet outside decoder's bounds, e.g. deeply nested data.
    _parse(result)
    return result


def pack(blob):
    """Return compact canonical bytes; original remains unchanged."""
    rows, source = _rows(blob)
    return _encode(rows, source)


def _integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def _dict_exact(obj, keys):
    return type(obj) is dict and set(obj) == keys


def unpack(packet, expected_source_sha256=None):
    """Return canonical receipt-list bytes; reject altered or noncanonical packets.
    Optional externally trusted source digest prevents self-consistent substitution.
    """
    obj = _parse(packet)
    if not _dict_exact(obj, {"schema", "count", "source_sha256", "groups", "order"}):
        raise ValueError("packet shape")
    if obj["schema"] != "dot-evidence-packet-v1":
        raise ValueError("packet schema")
    count, digest, groups, order = (obj[k] for k in ("count", "source_sha256", "groups", "order"))
    if not _integer(count, 1, MAX_ROWS) or type(digest) is not str or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("invalid count or digest")
    if expected_source_sha256 is not None and (type(expected_source_sha256) is not str or expected_source_sha256 != digest):
        raise ValueError("trusted source digest mismatch")
    if type(groups) is not list or not 1 <= len(groups) <= count or type(order) is not list or len(order) != count:
        raise ValueError("groups/order shape")
    if any(not _integer(i, 0, len(groups)-1) for i in order):
        raise ValueError("invalid group index")
    rebuilt, keysets, total = [], set(), 0
    # Bound reconstructed size before materializing repeated nested values.
    estimated_bytes = 2 + count - 1 + count * 2
    for group in groups:
        if not _dict_exact(group, {"keys", "count", "columns"}):
            raise ValueError("group shape")
        keys, n, columns = (group[k] for k in ("keys", "count", "columns"))
        if not _integer(n, 1, count) or type(keys) is not list or not 1 <= len(keys) <= MAX_KEYS or any(type(k) is not str for k in keys):
            raise ValueError("invalid group keys/count")
        if keys != sorted(set(keys)) or tuple(keys) in keysets or type(columns) is not list or len(columns) != len(keys):
            raise ValueError("invalid group keys/columns")
        keysets.add(tuple(keys))
        total += n
        if total > count:
            raise ValueError("group count overflow")
        estimate_overhead = sum(len(canonical(k))+1 for k in keys) + len(keys)-1
        estimated_bytes += n * estimate_overhead
        values = []
        for col in columns:
            if _dict_exact(col, {"values"}):
                vals = col["values"]
                if type(vals) is not list or len(vals) != n:
                    raise ValueError("direct column count")
                estimated_bytes += sum(len(canonical(v)) for v in vals)
            elif _dict_exact(col, {"dictionary", "ids"}):
                dictionary, ids = col["dictionary"], col["ids"]
                if type(dictionary) is not list or not 1 <= len(dictionary) <= n or type(ids) is not list or len(ids) != n:
                    raise ValueError("dictionary shape")
                encoded = [canonical(v) for v in dictionary]
                if len(set(encoded)) != len(dictionary) or any(not _integer(i, 0, len(dictionary)-1) for i in ids) or len(set(ids)) != len(dictionary):
                    raise ValueError("dictionary ids or ambiguity")
                estimated_bytes += sum(len(encoded[i]) for i in ids)
                vals = [dictionary[i] for i in ids]
            else:
                raise ValueError("column shape")
            if estimated_bytes > MAX_BYTES:
                raise ValueError("reconstructed bytes exceed bounds")
            values.append(vals)
        rebuilt.append([dict(zip(keys, vs)) for vs in zip(*values)])
    if total != count:
        raise ValueError("group count mismatch")
    offsets = [0]*len(groups)
    items = []
    for i in order:
        k = offsets[i]
        if k >= len(rebuilt[i]):
            raise ValueError("group order overflow")
        items.append(rebuilt[i][k])
        offsets[i] += 1
    if offsets != [len(g) for g in rebuilt]:
        raise ValueError("group order incomplete")
    # Verify tree expansion and canonical digest before returning bytes.
    _verify_tree(items)
    source = canonical(items)
    if len(source) != estimated_bytes or _sha(source) != digest:
        raise ValueError("source size/digest mismatch")
    if _encode(items, source) != packet:
        raise ValueError("noncanonical packet representation")
    return source
