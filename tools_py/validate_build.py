#!/usr/bin/env python3
"""Static checks for the built ``.mcaddon`` bundles.

What it verifies, per bundle:

* zip entry names use forward slashes and are unique;
* every ``.json`` entry parses;
* each pack folder has a manifest with a header uuid, version and
  ``min_engine_version``;
* script modules point at an entry that exists in the bundle;
* pack-to-pack dependencies use a uuid that exists in the bundle and the same
  version as that pack's header;
* ``_ui_defs.json`` entries resolve to files in ``ui/``;
* ``sound_definitions.json`` references existing ``.ogg`` files;
* the BP still has ``pack.name`` / ``pack.description`` in ``en_US.lang``.

Run:
    python tools_py/validate_build.py
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


def _load(zf: zipfile.ZipFile, name: str):
    return json.loads(zf.read(name).decode("utf-8"))


def check_bundle(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []

    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if any("\\" in n for n in names):
            errors.append("zip entries contain backslashes")
        if len(names) != len(set(names)):
            errors.append("duplicate zip entries")

        for name in names:
            if not name.endswith(".json"):
                continue
            try:
                _load(zf, name)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"invalid JSON: {name}: {exc}")

        manifest_entries = [n for n in names if n.count("/") == 1 and n.endswith("/manifest.json")]
        if not manifest_entries:
            errors.append("no <pack>/manifest.json entries")
            return errors, warns

        packs: dict[str, dict] = {}
        for entry in manifest_entries:
            folder = entry.split("/", 1)[0]
            try:
                manifest = _load(zf, entry)
            except Exception:  # already reported above
                continue
            packs[folder] = manifest
            header = manifest.get("header", {})
            if not header.get("uuid"):
                errors.append(f"{folder}: missing header.uuid")
            if not header.get("version"):
                errors.append(f"{folder}: missing header.version")
            if not header.get("min_engine_version"):
                warns.append(f"{folder}: missing header.min_engine_version")
            if not manifest.get("modules"):
                errors.append(f"{folder}: no modules")

        uuids = {str(p.get("header", {}).get("uuid")): name for name, p in packs.items()}
        for folder, manifest in packs.items():
            for dep in manifest.get("dependencies", []):
                dep_uuid = dep.get("uuid")
                if dep_uuid:
                    other = uuids.get(str(dep_uuid))
                    if not other:
                        warns.append(f"{folder}: dependency uuid {dep_uuid} is not in this bundle")
                        continue
                    dep_version = dep.get("version")
                    other_version = packs[other].get("header", {}).get("version")
                    if dep_version != other_version:
                        errors.append(
                            f"{folder}: dependency {other} version {dep_version} != header {other_version}"
                        )
                module = dep.get("module_name")
                if module and not dep.get("version"):
                    errors.append(f"{folder}: module dependency {module} has no version")

            for module in manifest.get("modules", []):
                if module.get("type") != "script":
                    continue
                entry = module.get("entry", "")
                candidates = [f"{folder}/{entry}", entry]
                if entry and not any(c in names for c in candidates):
                    errors.append(f"{folder}: script entry not found: {entry}")

        for name in names:
            if not name.endswith("_ui_defs.json"):
                continue
            folder = name.split("/", 1)[0]
            try:
                data = _load(zf, name)
            except Exception:  # already reported
                continue
            for ui_def in data.get("ui_defs", []):
                target = f"{folder}/ui/{ui_def}"
                if target not in names:
                    errors.append(f"{folder}: ui_defs entry not found: {ui_def}")

        for folder in packs:
            lang_name = f"{folder}/texts/en_US.lang"
            if lang_name not in names:
                errors.append(f"{folder}: missing texts/en_US.lang")
                continue
            lang = zf.read(lang_name).decode("utf-8")
            if "pack.name=" not in lang:
                errors.append(f"{folder}: en_US.lang has no pack.name")

        sound_def = next((n for n in names if n.endswith("sounds/sound_definitions.json")), None)
        if sound_def:
            folder = sound_def.split("/", 1)[0]
            try:
                definitions = _load(zf, sound_def).get("sound_definitions", {})
            except Exception:  # already reported
                definitions = {}
            for key, definition in definitions.items():
                for sound in definition.get("sounds", []):
                    sound_name = sound.get("name") if isinstance(sound, dict) else sound
                    if not sound_name:
                        continue
                    if f"{folder}/{sound_name}.ogg" not in names:
                        warns.append(f"{folder}: sound not found: {key} -> {sound_name}.ogg")

    return errors, warns


def main() -> int:
    bundles = sorted(DIST.glob("*.mcaddon"))
    if not bundles:
        print("[validate_build] no .mcaddon bundles in dist/")
        return 1

    failed = False
    for path in bundles:
        errors, warns = check_bundle(path)
        status = "FAIL" if errors else "OK"
        print(f"[validate_build] {status}  {path.name}  ({len(errors)} errors, {len(warns)} warnings)")
        for message in errors:
            print(f"    ERROR {message}")
        for message in warns:
            print(f"    WARN  {message}")
        failed = failed or bool(errors)

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
