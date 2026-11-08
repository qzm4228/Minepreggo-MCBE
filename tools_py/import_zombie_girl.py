#!/usr/bin/env python3
"""Port Minepreggo's zombie girl humanoid model (128x128) to Bedrock.

Source: .work/mp_src/dev/dixmk/minepreggo/cZ.java
  cZ.a(...)  -> shared humanoid skeleton/cubes
  cZ.aF()    -> base zombie girl
  cZ.bh()-bq -> pregnant P0-P9 layers

The Java humanoid Y axis points down from the shoulder line at y=24; the
shared build_geometry() converter mirrors it into Bedrock's Y-up space.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from minepreggo_player_models import build_geometry, method_body, parse_parts, read

ROOT = Path(r"H:\Projects\Addons\minepreggo")
SRC_TEX = ROOT / ".work/mod/assets/minepreggo/textures/entity/preggo/zombie"
RP = ROOT / "resource_pack"
GEO = RP / "models/entity/zombie_girl.geo.json"
TEX = RP / "textures/entity/minepreggo_custom"

BONE_RENAMES = {
    "right_arm": "rightarm",
    "left_arm": "leftarm",
    "right_leg": "rightleg",
    "left_leg": "leftleg",
}


def aliases_from(text: str) -> dict[str, str]:
    result = {}
    for match in re.finditer(
        r"PartDefinition\s+(\w+)\s*=\s*(\w+)\.m_171597_\(\"([^\"]+)\"\)",
        text,
    ):
        result[match.group(1)] = match.group(3)
    return result


def base_parts(f2: float, f3: float, f4: float) -> dict[str, dict]:
    helper = method_body(read("cZ.java"), "a")
    helper = helper.replace("(float)f2", f"(float){f2}f")
    helper = helper.replace("(float)f3", f"(float){f3}f")
    helper = helper.replace("(float)f4", f"(float){f4}f")
    parts = parse_parts(helper)
    parts["root"] = {
        "var": "root",
        "parent_var": None,
        "parent": "zombie_root",
        "translation": [0.0, 0.0, 0.0],
        "rotation": [0.0, 0.0, 0.0],
        "cubes": [],
    }
    return parts


def stage_parts(method: str) -> tuple[dict[str, dict], float, float, float]:
    text = method_body(read("cZ.java"), method)
    call = re.search(
        r"cZ\.a\(partDefinition,\s*([-\d.]+)f?,\s*([-\d.]+)f?,\s*([-\d.]+)f?\)",
        text,
    )
    f2, f3, f4 = (float(call.group(i)) for i in (1, 2, 3)) if call else (0.0, 0.0, 0.0)
    parts = base_parts(f2, f3, f4)
    extras = parse_parts(text, aliases_from(text))
    for name, part in extras.items():
        parts[name] = part
    return parts, f2, f3, f4


def rename_bones(geo: dict) -> dict:
    for bone in geo["bones"]:
        bone["name"] = BONE_RENAMES.get(bone["name"], bone["name"])
        parent = bone.get("parent")
        if parent:
            bone["parent"] = BONE_RENAMES.get(parent, parent)
    return geo


def add_humanoid_skeleton(geo: dict) -> dict:
    bones = [bone for bone in geo["bones"] if bone["name"] != "zombie_root"]
    by_name = {bone["name"]: bone for bone in bones}
    root = by_name.get("root")
    if root:
        root["parent"] = None
        root["pivot"] = [0.0, 0.0, 0.0]
    player = {"name": "player", "parent": "root", "pivot": [0.0, 0.0, 0.0]}
    waist = {"name": "waist", "parent": "player", "pivot": [0.0, 12.0, 0.0]}
    for name in ("head", "body", "rightarm", "leftarm"):
        if name in by_name:
            by_name[name]["parent"] = "waist"
    if "head" in by_name and "hat" in by_name:
        by_name["hat"]["parent"] = "head"
    for name in ("rightleg", "leftleg"):
        if name in by_name:
            by_name[name]["parent"] = "player"
    geo["bones"] = [*bones, player, waist]
    return geo


def build(name: str, identifier: str, parts: dict[str, dict], tex_size=(128, 128)) -> dict:
    geo = build_geometry(identifier, parts, "root", "zombie_root", tex_size)
    rename_bones(geo)
    return add_humanoid_skeleton(geo)


def main() -> int:
    base = build("base", "geometry.minepreggo.zombie_girl", base_parts(0.0, 0.0, 0.0))
    geometries = [base]
    methods = ["bh", "bi", "bj", "bk", "bl", "bm", "bn", "bo", "bp", "bq"]
    for stage, method in enumerate(methods):
        parts, *_ = stage_parts(method)
        geometries.append(
            build(f"p{stage}", f"geometry.minepreggo.zombie_girl_p{stage}", parts)
        )

    GEO.write_text(
        json.dumps(
            {"format_version": "1.12.0", "minecraft:geometry": geometries},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    TEX.mkdir(parents=True, exist_ok=True)
    for stage in range(10):
        src = SRC_TEX / f"zombie_girl_p{stage}.png"
        if src.exists():
            shutil.copyfile(src, TEX / f"zombie_girl_p{stage}.png")
    shutil.copyfile(SRC_TEX / "zombie_girl.png", TEX / "zombie_girl.png")

    print("[import_zombie_girl] base + P0-P9 geometry, 128x128 textures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
