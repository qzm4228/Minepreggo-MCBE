#!/usr/bin/env python3
"""Static checks for the generated Minepreggo player appearance."""
from __future__ import annotations

import json
from pathlib import Path

RP = Path(__file__).resolve().parent.parent / "resource_pack"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    errors = 0
    rec = load(RP / "entity/player.entity.json")["minecraft:client_entity"]["description"]
    geos = {}
    for name in ("models/entity/player.geo.json", "models/entity/minepreggo_player.geo.json"):
        for geo in load(RP / name)["minecraft:geometry"]:
            geos[geo["description"]["identifier"]] = geo
    anims = load(RP / "animations/minepreggo_player.animations.json")["animations"]
    bones = {bone["name"] for geo in geos.values() for bone in geo["bones"]}

    for name, animation in anims.items():
        missing = [bone for bone in animation.get("bones", {}) if bone not in bones]
        if missing:
            errors += 1
            print(f"[ERROR] {name}: missing bones {missing}")

    for key, identifier in rec["animations"].items():
        if identifier.startswith("animation.minepreggo.player.") and identifier not in anims:
            errors += 1
            print(f"[ERROR] animation alias {key}: missing {identifier}")

    for key, path in rec["textures"].items():
        if key in {"default", "cape"}:
            continue
        if not (RP / (path + ".png")).exists():
            errors += 1
            print(f"[ERROR] texture {key}: missing {path}.png")

    for key, identifier in rec["geometry"].items():
        if identifier.startswith("geometry.minepreggo.") and identifier not in geos:
            errors += 1
            print(f"[ERROR] geometry {key}: missing {identifier}")

    controllers = load(RP / "render_controllers/player_appearance.render_controllers.json")[
        "render_controllers"
    ]
    for name, rc in controllers.items():
        geo = rc["geometry"]
        if isinstance(geo, str):
            geo = [geo]
        for item in geo:
            if item.startswith("Geometry."):
                key = item.split(".", 1)[1]
                if key not in rec["geometry"]:
                    errors += 1
                    print(f"[ERROR] {name}: Geometry.{key} alias missing")
        for item in rc.get("textures", []):
            if item.startswith("Texture."):
                key = item.split(".", 1)[1]
                if key not in rec["textures"]:
                    errors += 1
                    print(f"[ERROR] {name}: Texture.{key} alias missing")

    for item in rec["render_controllers"]:
        name = next(iter(item))
        if "minepreggo" in name and name not in controllers:
            errors += 1
            print(f"[ERROR] entity references missing controller {name}")

    print(f"[validate_player_appearance] {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
