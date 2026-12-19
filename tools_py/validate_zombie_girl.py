#!/usr/bin/env python3
"""Static checks for the complete, animation-driven Minepreggo zombie girl port."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "resource_pack"
BP = ROOT / "behavior_pack"

EXPRESSION_KEYS = [
    "expr_closed_eyes",
    "expr_face_angry1",
    "expr_face_angry2",
    "expr_face_horny1",
    "expr_face_horny2",
    "expr_face_hostil",
    "expr_face_hostil_pain",
    "expr_face_hostil_surprised",
    "expr_face_pain1",
    "expr_face_pain2",
    "expr_face_pain3",
    "expr_face_pain4",
    "expr_face_post_miscarriage",
    "expr_face_post_partum",
    "expr_face_sad1",
    "expr_face_sad2",
    "expr_face_sad3",
    "expr_face_surprised1",
    "expr_face_surprised2",
]
BODY_ROOTS = ["zg_base_root", *(f"zg_p{i}_root" for i in range(10))]


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()[:24]
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    except OSError:
        return None


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    errors = 0
    shape = load(RP / "models/entity/zombie_girl.geo.json")
    geos = {geo["description"]["identifier"]: geo for geo in shape["minecraft:geometry"]}
    expected_geos = {
        "geometry.minepreggo.zombie_girl",
        "geometry.minepreggo.zombie_girl_expression",
        *(f"geometry.minepreggo.zombie_girl_p{i}" for i in range(10)),
    }
    for identifier in sorted(expected_geos):
        if identifier not in geos:
            errors += 1
            print(f"[ERROR] missing {identifier}")
            continue
        desc = geos[identifier]["description"]
        if (desc["texture_width"], desc["texture_height"]) != (128, 128):
            errors += 1
            print(f"[ERROR] {identifier}: texture size is not 128x128")

    base = geos.get("geometry.minepreggo.zombie_girl")
    if not base:
        errors += 1
        print("[ERROR] missing base zombie girl geometry")
    else:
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

    expression = geos.get("geometry.minepreggo.zombie_girl_expression")
    if not expression:
        errors += 1
        print("[ERROR] missing expression geometry")
    else:
        names = {bone["name"] for bone in expression["bones"]}
        if not {"head", "hat"} <= names:
            errors += 1
            print("[ERROR] expression geometry must contain head and hat bones")

    for index, root in enumerate(BODY_ROOTS):
        identifier = (
            "geometry.minepreggo.zombie_girl"
            if index == 0
            else f"geometry.minepreggo.zombie_girl_p{index - 1}"
        )
        geo = geos.get(identifier)
        if not geo:
            continue
        if root not in {bone["name"] for bone in geo["bones"]}:
            errors += 1
            print(f"[ERROR] {identifier}: missing root bone {root}")

    entity = load(RP / "entity/zombie_girl.entity.json")
    desc = entity["minecraft:client_entity"]["description"]
    if desc.get("animation_controllers"):
        errors += 1
        print("[ERROR] description.animation_controllers is invalid; use animations map")
    if "idle_walk" not in (desc.get("animations") or {}):
        errors += 1
        print("[ERROR] idle_walk is not registered in animations")
    animations_map = desc.get("animations") or {}
    for index in range(len(BODY_ROOTS)):
        key = "body_base" if index == 0 else f"body_p{index - 1}"
        if key not in animations_map:
            errors += 1
            print(f"[ERROR] {key} is not registered in animations")

    expected_textures = {
        "default",
        "naked",
        "ill",
        "expr_none",
        *(f"p{i}" for i in range(10)),
        *(f"p{i}_naked" for i in range(10)),
        *EXPRESSION_KEYS,
    }
    textures = desc.get("textures") or {}
    if set(textures) != expected_textures:
        errors += 1
        print(
            "[ERROR] zombie girl texture keys mismatch: "
            f"missing={sorted(expected_textures - set(textures))}, "
            f"extra={sorted(set(textures) - expected_textures)}"
        )
    for key, logical in textures.items():
        file = RP / f"{logical}.png"
        if png_size(file) != (128, 128):
            errors += 1
            print(f"[ERROR] texture {key}: {file} is not a 128x128 PNG")

    geometry = desc.get("geometry") or {}
    expected_geometry_keys = {"default", "expression", *(f"p{i}" for i in range(10))}
    if set(geometry) != expected_geometry_keys:
        errors += 1
        print(f"[ERROR] geometry aliases mismatch: {sorted(geometry)}")
    for key, identifier in geometry.items():
        if identifier not in geos:
            errors += 1
            print(f"[ERROR] geometry {key}: missing {identifier}")

    rc = load(RP / "render_controllers/zombie_girl.render_controllers.json")[
        "render_controllers"
    ]
    expected_controllers = {
        f"controller.render.minepreggo.zombie_girl.{name}"
        for name in ("base", *(f"p{i}" for i in range(10)), "expression")
    }
    if set(desc.get("render_controllers") or []) != expected_controllers:
        errors += 1
        print("[ERROR] render_controllers list does not match the expected 12 controllers")
    baby_controller = "controller.render.minepreggo.zombie_girl.baby"
    if set(rc) != expected_controllers | {baby_controller}:
        errors += 1
        print("[ERROR] render controller definitions do not match the expected set")
    for name, controller in rc.items():
        geo = controller.get("geometry")
        if geo.startswith("Geometry."):
            key = geo.split(".", 1)[1]
            if key not in geometry:
                errors += 1
                print(f"[ERROR] {name}: Geometry.{key} alias missing")
        arrays = (controller.get("arrays") or {}).get("textures") or {}
        for array in arrays.values():
            for texture in array:
                if texture.startswith("Texture."):
                    key = texture.split(".", 1)[1]
                    if key not in textures:
                        errors += 1
                        print(f"[ERROR] {name}: Texture.{key} alias missing")
        for texture in controller.get("textures", []):
            if texture.startswith("Texture."):
                key = texture.split(".", 1)[1]
                if key not in textures:
                    errors += 1
                    print(f"[ERROR] {name}: Texture.{key} alias missing")

    appearance = load(RP / "animations/zombie_girl.appearance.animations.json")[
        "animations"
    ]
    for index, root in enumerate(BODY_ROOTS):
        name = "body_base" if index == 0 else f"body_p{index - 1}"
        identifier = f"animation.minepreggo.zombie_girl.{name}"
        if identifier not in appearance:
            errors += 1
            print(f"[ERROR] missing {identifier}")
            continue
        bones = appearance[identifier].get("bones") or {}
        for expected in BODY_ROOTS:
            if expected not in bones:
                errors += 1
                print(f"[ERROR] {identifier}: missing bone {expected}")
        if float((bones.get(root) or {}).get("scale", [0])[0]) != 1.0:
            errors += 1
            print(f"[ERROR] {identifier}: selected root {root} is not scale 1")

    baby = load(RP / "entity/zombie_girl_baby.entity.json")[
        "minecraft:client_entity"
    ]["description"]
    if baby.get("render_controllers") != [
        "controller.render.minepreggo.zombie_girl.baby"
    ]:
        errors += 1
        print("[ERROR] zombie girl baby does not use the baby render controller")

    behavior = load(BP / "entities/zombie_girl.json")["minecraft:entity"]
    props = behavior["description"].get("properties") or {}
    for key in (
        "minepreggo:zombie_pregnant",
        "minepreggo:zombie_stage",
        "minepreggo:zombie_naked",
        "minepreggo:zombie_form",
        "minepreggo:zombie_expression",
    ):
        if key not in props:
            errors += 1
            print(f"[ERROR] behavior entity missing property {key}")
    if props.get("minepreggo:zombie_stage", {}).get("range") != [0, 9]:
        errors += 1
        print("[ERROR] zombie_stage range must be [0, 9]")
    if props.get("minepreggo:zombie_expression", {}).get("range") != [0, 19]:
        errors += 1
        print("[ERROR] zombie_expression range must be [0, 19]")

    animations = load(RP / "animations/zombie_girl.animations.json")["animations"]
    for name in ("idle", "walk"):
        identifier = f"animation.minepreggo.zombie_girl.{name}"
        if identifier not in animations:
            errors += 1
            print(f"[ERROR] missing {identifier}")

    print(f"[validate_zombie_girl] {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
