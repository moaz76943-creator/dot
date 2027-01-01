"""Read-only source identity gate. This does not certify code safety or runtime."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

MANIFEST_SHA = "2f81e13e07493b1dcfcc79838d3e3b653fea0222da630950e3ee60250d063e99"
PINNED = {
    "manifold": (
        "https://github.com/elalish/manifold",
        "aed97383acd094afca00a20968bc1c1cf9bb3167",
    ),
    "gltf": (
        "https://github.com/donmccurdy/glTF-Transform",
        "18cd42c548ffce8b7697fada34bd334816a86c33",
    ),
}
ALLOWED = {
    "manifold": {
        "LICENSE", "bindings/wasm/LICENSE", "bindings/wasm/manifold-cad/LICENSE",
        "bindings/wasm/manifold-cad/lib/math.ts",
        *("include/manifold/" + name + ".h" for name in
          ("manifold", "mesh", "math", "linalg", "common", "cross_section",
           "vec_view", "optional_assert")),
    },
    "gltf": {
        "LICENSE.md", "packages/functions/LICENSE.md",
        *("packages/functions/src/" + name + ".ts" for name in
          ("weld", "compact-primitive", "dedup", "clean-primitive", "get-vertex-count",
           "get-bounds", "hash-table", "utils")),
    },
}
SUPPORT = {"MANIFEST.json", "README.md", "verify_quarantine.py", "test_verify_quarantine.py"}

class VerificationError(ValueError):
    pass

def require(condition: bool, detail: str) -> None:
    if not condition:
        raise VerificationError(detail)

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def validate_path(tool: str, value: str) -> str:
    require(tool in ALLOWED and isinstance(value, str), "invalid tool/path")
    require(bool(re.fullmatch(r"[A-Za-z0-9._/-]+", value)), "unsafe path character")
    parts = value.split("/")
    require(all(p not in {"", ".", ".."} for p in parts), "unsafe path component")
    require(not PurePosixPath(value).is_absolute(), "absolute path")
    require(value in ALLOWED[tool], "path not in tool-specific allowlist: " + value)
    return value

def walk_inventory(root: Path) -> tuple[set[str], set[str]]:
    require(stat.S_ISDIR(root.lstat().st_mode), "root not real directory")
    files: set[str] = set()
    dirs: set[str] = set()
    def fail_walk(err: OSError):
        raise VerificationError(str(err))
    for base, subdirs, names in os.walk(root, followlinks=False, onerror=fail_walk):
        for name in subdirs:
            p = Path(base) / name
            require(stat.S_ISDIR(p.lstat().st_mode), "non-directory/symlink: " + str(p))
            dirs.add(p.relative_to(root).as_posix())
        for name in names:
            p = Path(base) / name
            require(stat.S_ISREG(p.lstat().st_mode), "non-regular file/symlink: " + str(p))
            files.add(p.relative_to(root).as_posix())
    return files, dirs

def read_regular_beneath(root: Path, rel: str) -> bytes:
    # Linux openat traversal: no symlink on any component, including parent dirs.
    parts = rel.split("/")
    require(all(x not in {"", ".", ".."} for x in parts), "unsafe read path")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(root, directory_flags)
    try:
        for part in parts[:-1]:
            child = os.open(part, directory_flags, dir_fd=directory)
            os.close(directory)
            directory = child
        descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "source no longer regular")
            return stream.read()
    finally:
        os.close(directory)

def verify(root: Path) -> dict:
    root = Path(root)
    actual, actual_dirs = walk_inventory(root)
    allowed_sources = {f"{tool}/{p}" for tool, paths in ALLOWED.items() for p in paths}
    expected = SUPPORT | allowed_sources
    expected_dirs = {parent.as_posix() for f in expected for parent in PurePosixPath(f).parents if parent != PurePosixPath(".")}
    require(actual == expected, f"inventory mismatch: missing={sorted(expected-actual)} extra={sorted(actual-expected)}")
    require(actual_dirs == expected_dirs, f"directory mismatch: missing={sorted(expected_dirs-actual_dirs)} extra={sorted(actual_dirs-expected_dirs)}")
    raw = read_regular_beneath(root, "MANIFEST.json")
    require(digest(raw) == MANIFEST_SHA, "pinned manifest SHA-256 mismatch")
    data = json.loads(raw)
    require(data["schema_version"] == 1, "unexpected manifest schema")
    seen_tools: set[str] = set()
    seen: set[str] = set()
    total = 0
    for repo in data["repos"]:
        tool = repo["tool"]
        require(tool in PINNED and tool not in seen_tools, "unknown or duplicate tool")
        seen_tools.add(tool)
        url, commit = PINNED[tool]
        require((repo["url"], repo["commit"]) == (url, commit), "unexpected source pin")
        subtotal = 0
        for entry in repo["files"]:
            rel = validate_path(tool, entry["path"])
            full = f"{tool}/{rel}"
            require(full not in seen, "duplicate source path")
            seen.add(full)
            require(entry["url"] == f"{url}/blob/{commit}/{rel}", "unexpected source URL")
            require(type(entry["bytes"]) is int and entry["bytes"] >= 0, "invalid file size")
            b = read_regular_beneath(root, full)
            require(len(b) == entry["bytes"], "byte length mismatch: " + full)
            require(digest(b) == entry["sha256"], "SHA-256 mismatch: " + full)
            require(git_blob(b) == entry["git_blob"], "Git blob mismatch: " + full)
            subtotal += len(b)
        require(subtotal == repo["bytes"], "tool byte total mismatch")
        total += subtotal
    require(seen_tools == set(PINNED) and seen == allowed_sources, "manifest inventory mismatch")
    return {"status": "PASS", "files": len(seen), "bytes": total,
            "manifest_sha256": MANIFEST_SHA, "execution_safety": "NOT_VERIFIED"}

if __name__ == "__main__":
    try:
        print(json.dumps(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent), indent=2))
    except (OSError, VerificationError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
