#!/usr/bin/env python3
"""Minepreggo -> Bedrock generator (skeleton + asset baseline).

This is the Minepreggo counterpart of the inherited PCraftRevorn generator. It
deliberately does **not** wipe ``behavior_pack`` / ``resource_pack``: the
handwritten skeleton (manifests, scripts, UI) lives there and must survive every
run. Only generated asset folders are rebuilt.

Inputs (all optional; the skeleton is still valid without them):

    .work/mod/assets/minepreggo/lang/*.json      -> texts/<lang>.lang
    .work/mod/assets/minepreggo/textures/**      -> textures/<kind>/minepreggo/**
    .work/mod/assets/minepreggo/sounds/**        -> sounds/minepreggo/**
    .work/mod/assets/minepreggo/sounds.json      -> sounds/sound_definitions.json
    .work/mod/logo.png                           -> pack_icon.png (BP + RP)

Run:
    python tools_py/extract_jar.py
    python tools_py/generate.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT, copy, read_json, rmrf, write_json, write_text  # noqa: E402

PROJECT = ROOT / "config" / "project.json"
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"

# Java resource folder -> Bedrock texture folder.
TEX_KINDS = {
    "item": "items",
    "block": "blocks",
    "entity": "entity",
    "gui": "gui",
    "mob_effect": "mob_effect",
    "models": "models",
    "particle": "particle",
    "misc": "misc",
}

# Java lang file stem -> Bedrock locale code.
LANG_CODES = {
    "en_us": "en_US",
    "zh_cn": "zh_CN",
    "zh_tw": "zh_TW",
    "ko_kr": "ko_KR",
    "ru_ru": "ru_RU",
    "es_mx": "es_MX",
    "vi_vn": "vi_VN",
    "ja_jp": "ja_JP",
    "de_de": "de_DE",
    "fr_fr": "fr_FR",
}

SKELETON_DIRS = [
    BP / "blocks",
    BP / "entities",
    BP / "items",
    BP / "loot_tables",
    BP / "recipes",
    BP / "scripts" / "minepreggo",
    BP / "spawn_rules",
    BP / "texts",
    RP / "animation_controllers",
    RP / "animations",
    RP / "entity",
    RP / "models" / "entity",
    RP / "models" / "blocks",
    RP / "particles",
    RP / "render_controllers",
    RP / "sounds",
    RP / "texts",
    RP / "textures",
    RP / "ui",
]


def load_project() -> dict:
    return read_json(PROJECT) if PROJECT.exists() else {}


# --------------------------------------------------------------------------- #
# texts
# --------------------------------------------------------------------------- #
def to_bedrock_key(key: str) -> str:
    """Translate the Java lang keys we can map 1:1 onto Bedrock keys.

    Unknown keys (GUI labels, subtitles, ...) are kept verbatim so the source
    translation stays available in the lang file.
    """
    rules = (
        ("item.minepreggo.", "item.minepreggo:", False),
        ("entity.minepreggo.", "entity.minepreggo:", True),
        ("block.minepreggo.", "tile.minepreggo:", True),
        ("effect.minepreggo.", "effect.minepreggo:", False),
    )
    for old, new, needs_name in rules:
        if not key.startswith(old):
            continue
        rest = key[len(old):]
        if needs_name and not rest.endswith((".name", ".tooltip")):
            rest += ".name"
        return new + rest
    return key


def read_lang(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            out[key] = value
    return out


def clean_value(value: str) -> str:
    """A .lang file is line based; keep multi-line Java book pages on one line."""
    return value.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def write_lang(path: Path, entries: dict[str, str]) -> None:
    """Merge entries into an existing .lang file (parser-friendly order)."""
    merged = read_lang(path)
    merged.update(entries)
    write_text(path, "\n".join(f"{k}={v}" for k, v in merged.items()) + "\n")


def import_lang(assets: Path) -> int:
    src = assets / "lang"
    if not src.is_dir():
        return 0
    imported = 0
    for path in sorted(src.glob("*.json")):
        code = LANG_CODES.get(path.stem.lower())
        if not code:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            print(f"[generate] skip malformed lang {path.name}: {exc}")
            continue
        entries = {to_bedrock_key(str(k)): clean_value(str(v)) for k, v in data.items()}
        write_lang(RP / "texts" / f"{code}.lang", entries)
        imported += len(entries)

    # Keep languages.json in sync; build_config.py unions it again later.
    languages_path = RP / "texts" / "languages.json"
    existing: list[str] = []
    if languages_path.exists():
        try:
            existing = json.loads(languages_path.read_text(encoding="utf-8"))
        except ValueError:
            existing = []
    present = sorted(p.stem for p in (RP / "texts").glob("*.lang"))
    union = list(dict.fromkeys([*existing, *present]))
    write_text(languages_path, json.dumps(union))
    return imported


# --------------------------------------------------------------------------- #
# textures / sounds / icon
# --------------------------------------------------------------------------- #
def import_textures(assets: Path) -> int:
    src = assets / "textures"
    if not src.is_dir():
        return 0

    # Generated destinations only; handwritten textures elsewhere are untouched.
    for kind in set(TEX_KINDS.values()):
        rmrf(RP / "textures" / kind / "minepreggo")

    count = 0
    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(src)
        if len(rel.parts) == 1:
            dest = RP / "textures" / "minepreggo" / rel.name
        else:
            kind = TEX_KINDS.get(rel.parts[0], rel.parts[0])
            dest = RP / "textures" / kind / "minepreggo" / Path(*rel.parts[1:])
        copy(path, dest)
        count += 1
    return count


def import_sounds(assets: Path) -> int:
    src = assets / "sounds"
    if not src.is_dir():
        return 0

    rmrf(RP / "sounds" / "minepreggo")
    count = 0
    for path in sorted(src.rglob("*")):
        if path.is_file():
            copy(path, RP / "sounds" / "minepreggo" / path.relative_to(src))
            count += 1

    sounds_json = assets / "sounds.json"
    if sounds_json.exists():
        java = json.loads(sounds_json.read_text(encoding="utf-8"))
        definitions: dict[str, dict] = {}
        for name, entry in java.items():
            sounds = []
            for item in entry.get("sounds", []):
                if isinstance(item, str):
                    sound_name = item
                    extra = {}
                else:
                    sound_name = item.get("name", "")
                    extra = {k: v for k, v in item.items() if k in ("stream", "volume", "pitch", "weight")}
                sound_path = sound_name.split(":", 1)[-1]
                sounds.append({"name": f"sounds/minepreggo/{sound_path}", **extra})
            if sounds:
                definitions[f"minepreggo.{name}"] = {"category": "neutral", "sounds": sounds}
        write_json(
            RP / "sounds" / "sound_definitions.json",
            {"format_version": "1.14.0", "sound_definitions": definitions},
        )
    return count


def import_icon(src_root: Path) -> bool:
    logo = src_root / "logo.png"
    if not logo.exists():
        return False
    for pack in (BP, RP):
        copy(logo, pack / "pack_icon.png")
    return True


# --------------------------------------------------------------------------- #
def main() -> int:
    project = load_project()
    assets = ROOT / project.get("source_dir", ".work/mod") / "assets" / project.get("namespace", "minepreggo")

    for path in SKELETON_DIRS:
        path.mkdir(parents=True, exist_ok=True)

    if not assets.is_dir():
        print(f"[generate] no extracted assets at {assets}")
        print("[generate] skeleton is ready; run tools_py/extract_jar.py then rerun")
        return 0

    lang = import_lang(assets)
    textures = import_textures(assets)
    sounds = import_sounds(assets)
    icon = import_icon(assets.parent.parent)

    print(f"[generate] lang entries : {lang}")
    print(f"[generate] textures     : {textures}")
    print(f"[generate] sound files  : {sounds}")
    print(f"[generate] pack icon    : {'yes' if icon else 'no'}")
    print(f"[generate] assets from  : {assets}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
