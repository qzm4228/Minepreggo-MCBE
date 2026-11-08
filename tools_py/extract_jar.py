#!/usr/bin/env python3
"""Extract the Minepreggo Java jar into the gitignored ``.work/mod`` tree.

The jar is the source of truth for assets and data. It is extracted once and
reused by ``generate.py``; pass ``--force`` to re-extract after replacing it.

Run:
    python tools_py/extract_jar.py
    python tools_py/extract_jar.py --force
"""
from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / "config" / "project.json"


def load_project() -> dict:
    if not PROJECT.exists():
        return {}
    return json.loads(PROJECT.read_text(encoding="utf-8"))


def safe_extract(zf: zipfile.ZipFile, dest: Path) -> int:
    dest = dest.resolve()
    count = 0
    for info in zf.infolist():
        target = (dest / info.filename).resolve()
        if not str(target).startswith(str(dest)):
            raise SystemExit(f"[extract_jar] refusing path outside target: {info.filename}")
        if info.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
        count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    force = "--force" in argv
    project = load_project()

    jar = ROOT / project.get("source_jar", "jar/minepreggo.jar")
    dest = ROOT / project.get("source_dir", ".work/mod")

    if not jar.exists():
        print(f"[extract_jar] jar not found, skipping: {jar}")
        return 0

    marker = dest / "pack.mcmeta"
    if marker.exists() and not force:
        print(f"[extract_jar] already extracted: {dest} (use --force to redo)")
        return 0

    if dest.exists():
        print(f"[extract_jar] clearing {dest}")
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(jar) as zf:
        count = safe_extract(zf, dest)

    print(f"[extract_jar] {count} files -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
