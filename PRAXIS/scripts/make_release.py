#!/usr/bin/env python3
"""Build the PRAXIS release artifact.

Creates dist/PRAXIS-<version>.tar.gz containing source, docs and tests
(never the venv, runs, solutions or caches) plus a SHA-256 checksum.
"""
from __future__ import annotations
import hashlib
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = [
    "praxis", "experiments", "tests", "scripts", "docs",
    "README.md", "DESIGN.md", "CHANGELOG.md", "RELEASE_NOTES.md",
    "CONTRIBUTING.md", "pyproject.toml", "VERSION", "requirements.txt",
    "reproduce.sh",
]
SKIP_DIRS = {"__pycache__", ".venv", "runs", "solutions", "dist", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".npz", ".safetensors"}


def _wanted(path: Path) -> bool:
    if path.suffix in SKIP_SUFFIXES:
        return False
    return not any(part in SKIP_DIRS for part in path.parts)


def main() -> int:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    name = f"PRAXIS-{version}"
    archive = dist / f"{name}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for rel in INCLUDE:
            src = ROOT / rel
            if not src.exists():
                raise SystemExit(f"missing release input: {rel}")
            if src.is_file():
                tar.add(src, arcname=f"{name}/{rel}")
                continue
            for p in sorted(src.rglob("*")):
                if p.is_dir() or not _wanted(p):
                    continue
                tar.add(p, arcname=f"{name}/{p.relative_to(ROOT)}")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (dist / f"{name}.sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    print(f"wrote {archive} ({archive.stat().st_size / 1e6:.2f} MB)")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
