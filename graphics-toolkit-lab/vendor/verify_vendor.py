"""Verify the pinned reduced source tree; never execute vendored code."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath


def verify(root: Path) -> list[str]:
    root = root.resolve()
    try:
        manifest = json.loads((root / "tools_manifest.json").read_text())
        if manifest["schema"] != "dot.graphics.vendor.v1":
            return ["invalid manifest schema"]
        files = [item for package in manifest["packages"] for item in package["files"]]
    except (OSError, KeyError, ValueError, TypeError) as exc:
        return [f"invalid manifest: {exc}"]
    errors, expected = [], set()
    for f in files:
        try:
            rel = PurePosixPath(f["path"])
            if (
                rel.is_absolute() or ".." in rel.parts or not rel.parts
                or rel.parts[0] != "sources" or len(rel.parts) < 3
                or str(rel) != f["path"] or str(rel) in expected
            ):
                errors.append(f"invalid/duplicate path: {rel}")
                continue
            expected.add(str(rel))
            p = root / rel
            if any((root.joinpath(*rel.parts[:i])).is_symlink()
                   for i in range(1, len(rel.parts) + 1)):
                errors.append(f"symlink: {rel}")
                continue
            if not p.is_file():
                errors.append(f"missing: {rel}")
                continue
            if p.stat().st_size != f["bytes"] or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
                errors.append(f"changed: {rel}")
        except (KeyError, TypeError, OSError) as exc:
            errors.append(f"invalid entry: {exc}")
    actual = set()
    sources = root / "sources"
    if sources.is_symlink():
        errors.append("symlink: sources")
    else:
        for p in sources.rglob("*"):
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                errors.append(f"symlink: {rel}")
            elif p.is_file():
                actual.add(rel)
    errors.extend(f"unexpected: {rel}" for rel in sorted(actual - expected))
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    failures = verify(args.root)
    print(json.dumps({"pass": not failures, "scope": "local source integrity only", "errors": failures}, indent=2))
    raise SystemExit(bool(failures))
