#!/usr/bin/env python3
"""Static checks for the Minepreggo zombie girl port."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "resource_pack"


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()[:24]
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    except OSError:
        return None


def main() -> int:
    errors = 0
    shape = json.loads((RP / "models/entity/zombie_girl.geo.json").read_text(encoding="utf-8"))
    geos = {geo["description"]["identifier"]: geo for geo in shape["minecraft:geometry"]}
    for stage in range(10):
        identifier = f"geometry.minepreggo.zombie_girl_p{stage}"
        if identifier not in geos:
            errors += 1
            print(f"[ERROR] missing {identifier}")
            continue
        desc = geos[identifier]["description"]
        if (desc["texture_width"], desc["texture_height"]) != (128, 128):
            errors += 1
            print(f"[ERROR] {identifier}: texture size is not 128x128")
        texture = RP / f"textures/entity/minepreggo_custom/zombie_girl_p{stage}.png"
        if png_size(texture) != (128, 128):
            errors += 1
            print(f"[ERROR] {texture}: not a 128x128 PNG")

    base = geos.get("geometry.minepreggo.zombie_girl")
    if not base:
        errors += 1
        print("[ERROR] missing base zombie girl geometry")
    else:
        desc = base["description"]
        if (desc["texture_width"], desc["texture_height"]) != (128, 128):
            errors += 1
            print("[ERROR] base geometry texture size is not 128x128")
        names = {bone["name"] for bone in base["bones"]}
        for expected in ("head", "hat", "body", "rightarm", "leftarm", "rightleg", "leftleg"):
            if expected not in names:
                errors += 1
                print(f"[ERROR] base geometry missing bone {expected}")
        arms = {bone["name"]: bone for bone in base["bones"] if bone["name"] in ("rightarm", "leftarm")}
        for name, bone in arms.items():
            rotation = bone.get("rotation") or [0, 0, 0]
            if abs(float(rotation[0]) - 90.0) > 0.5:
                errors += 1
                print(f"[ERROR] {name}: expected forward zombie arm rotation, got {rotation}")

    texture = RP / "textures/entity/minepreggo_custom/zombie_girl.png"
    if png_size(texture) != (128, 128):
        errors += 1
        print(f"[ERROR] {texture}: base texture is not 128x128")

    entity = json.loads((RP / "entity/zombie_girl.entity.json").read_text(encoding="utf-8"))
    desc = entity["minecraft:client_entity"]["description"]
    if desc.get("animation_controllers"):
        errors += 1
        print("[ERROR] description.animation_controllers is invalid; use animations map")
    if "idle_walk" not in (desc.get("animations") or {}):
        errors += 1
        print("[ERROR] idle_walk controller is not registered in animations")

    animations = json.loads((RP / "animations/zombie_girl.animations.json").read_text(encoding="utf-8"))[
        "animations"
    ]
    for name in ("idle", "walk"):
        identifier = f"animation.minepreggo.zombie_girl.{name}"
        if identifier not in animations:
            errors += 1
            print(f"[ERROR] missing {identifier}")

    print(f"[validate_zombie_girl] {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
