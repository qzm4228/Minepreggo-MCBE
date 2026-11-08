"""Minepreggo [Bedrock] — production pipeline.

Usage:
    python tools_py/pipeline.py                 # build config/version.json as-is
    python tools_py/pipeline.py 26.1108.0       # set the version, then build

The version lives in exactly one place: ``config/version.json``. The generators
read it and the builder stamps it into every manifest and dist file name.

Steps:
    extract_jar  -> unzip the Java jar into .work/mod (skipped if already done)
    generate     -> skeleton + asset baseline (textures / sounds / lang)
    build_config -> config-driven, multi-target, PC + Mobile .mcaddon

PCraftRevorn-specific generators (``generate_pcraft_legacy.py``,
``generate_entities.py``, ``generate_community.py``, ``generate_vcm.py``, ...)
are kept for reference and are **not** part of this pipeline.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION_FILE = ROOT / "config" / "version.json"


def parse_version(value) -> tuple[int, int, int]:
    s = str(value).strip()
    m = re.match(r"^(\d{6})-beta-(\d+)$", s)
    if m:
        return (int(m.group(1)), 0, int(m.group(2)))
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)$", s)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    raise SystemExit(f"[pipeline] bad version string: {s!r}")


def read_version() -> str:
    try:
        raw = json.loads(VERSION_FILE.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError):
        raw = None
    return str(raw or "0.1.0").strip()


def write_version(label: str) -> None:
    parse_version(label)  # validate before touching the file
    VERSION_FILE.write_text(json.dumps({"version": label}, indent=2) + "\n", encoding="utf-8")
    print(f"[pipeline] version.json -> {label}", flush=True)


def run(script: str, *args: str) -> None:
    print(f"[pipeline] >>> {script} {' '.join(args)}".rstrip(), flush=True)
    r = subprocess.run([sys.executable, str(HERE / script), *args])
    if r.returncode != 0:
        sys.exit(r.returncode)


def main() -> None:
    args = [a for a in sys.argv[1:] if a.strip()]
    if args:
        write_version(args[0].strip())

    label = read_version()
    print(f"[pipeline] version = {label} {parse_version(label)} (config/version.json)", flush=True)

    run("extract_jar.py")
    run("generate.py")
    run("import_player_appearance.py")
    run("import_zombie_girl.py")
    run("validate_content.py")
    run("validate_player_appearance.py")
    run("validate_zombie_girl.py")
    run("build_config.py")
    run("validate_build.py")


if __name__ == "__main__":
    main()
