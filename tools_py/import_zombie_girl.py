#!/usr/bin/env python3
"""Port Minepreggo's zombie girl humanoid models and full texture set to Bedrock.

Source: .work/mp_src/dev/dixmk/minepreggo/cZ.java
  cZ.a(...)  -> shared humanoid skeleton/cubes
  cZ.aF()    -> base zombie girl
  cZ.bh()-bq -> pregnant P0-P9 layers

Source textures: .work/mod/assets/minepreggo/textures/entity/preggo/zombie
  zombie_girl[_naked].png
  zombie_girl_p0..p9[_naked].png
  ill_zombie_girl.png
  expressions/*.png (19 face expression overlays)

The Java humanoid Y axis points down from the shoulder line at y=24; the
shared build_geometry() converter mirrors it into Bedrock's Y-up space.

Runtime selection is server-driven through three client-synced entity
properties:
  minepreggo:zombie_stage  int 0-9
  minepreggo:zombie_naked  bool
  minepreggo:zombie_form   int 0=normal, 1=ill
"""
from __future__ import annotations

import json
import re
import shutil
import struct
import zlib
from pathlib import Path

from minepreggo_player_models import build_geometry, method_body, parse_parts, read

ROOT = Path(r"H:\Projects\Addons\minepreggo")
SRC_TEX = ROOT / ".work/mod/assets/minepreggo/textures/entity/preggo/zombie"
RP = ROOT / "resource_pack"
GEO = RP / "models/entity/zombie_girl.geo.json"
RC = RP / "render_controllers/zombie_girl.render_controllers.json"
ENTITY = RP / "entity/zombie_girl.entity.json"
TEX = RP / "textures/entity/minepreggo_custom"

TEXTURE_ROOT = "textures/entity/minepreggo_custom"
CONTROLLER_PREFIX = "controller.render.minepreggo.zombie_girl"
BONE_RENAMES = {
    "right_arm": "rightarm",
    "left_arm": "leftarm",
    "right_leg": "rightleg",
    "left_leg": "leftleg",
}
STAGE_METHODS = ["bh", "bi", "bj", "bk", "bl", "bm", "bn", "bo", "bp", "bq"]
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


def add_humanoid_skeleton(geo: dict, root_name: str) -> dict:
    bones = [bone for bone in geo["bones"] if bone["name"] != "zombie_root"]
    by_name = {bone["name"]: bone for bone in bones}
    root = by_name.get("root")
    if root:
        root["name"] = root_name
        root["parent"] = None
        root["pivot"] = [0.0, 0.0, 0.0]
    player = {"name": "player", "parent": root_name, "pivot": [0.0, 0.0, 0.0]}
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


def build(
    identifier: str,
    parts: dict[str, dict],
    root_name: str,
    tex_size=(128, 128),
) -> dict:
    geo = build_geometry(identifier, parts, "root", "zombie_root", tex_size)
    rename_bones(geo)
    return add_humanoid_skeleton(geo, root_name)


def expression_geometry() -> dict:
    """Head/hat-only overlay geometry for the 19 face expression textures."""
    root_name = "zg_expr_root"
    geo = build(
        "geometry.minepreggo.zombie_girl_expression",
        base_parts(0.0, 0.0, 0.0),
        root_name,
    )
    keep = {root_name, "player", "waist", "head", "hat"}
    geo["bones"] = [bone for bone in geo["bones"] if bone["name"] in keep]
    for bone in geo["bones"]:
        if bone["name"] not in {"head", "hat"}:
            continue
        for cube in bone.get("cubes", []):
            inflate = float(cube.get("inflate", 0.0))
            cube["inflate"] = max(0.01, inflate + 0.01)
    return geo


def write_geometry() -> None:
    base = build(
        "geometry.minepreggo.zombie_girl",
        base_parts(0.0, 0.0, 0.0),
        "zg_base_root",
    )
    geometries = [base]
    for stage, method in enumerate(STAGE_METHODS):
        parts, *_ = stage_parts(method)
        geometries.append(
            build(
                f"geometry.minepreggo.zombie_girl_p{stage}",
                parts,
                f"zg_p{stage}_root",
            )
        )
    geometries.append(expression_geometry())
    GEO.write_text(
        json.dumps(
            {"format_version": "1.12.0", "minecraft:geometry": geometries},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def write_blank_png(path: Path) -> None:
    """Write a 128x128 fully transparent RGBA PNG without Pillow."""
    width = height = 128
    raw = b"".join(b"\x00" + b"\x00\x00\x00\x00" * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(
            b"IHDR",
            struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0),
        )
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def copy_textures() -> dict[str, str]:
    """Copy every zombie girl PNG and return texture-key -> logical path."""
    TEX.mkdir(parents=True, exist_ok=True)
    keys: dict[str, str] = {}
    for src in sorted(SRC_TEX.rglob("*.png")):
        rel = src.relative_to(SRC_TEX)
        dst = TEX / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        logical = f"{TEXTURE_ROOT}/{rel.with_suffix('').as_posix()}"
        stem = src.stem
        if rel.parent.name == "expressions":
            key = "expr_" + stem.removeprefix("zombie_girl_")
        elif stem == "zombie_girl":
            key = "default"
        elif stem == "zombie_girl_naked":
            key = "naked"
        elif stem == "ill_zombie_girl":
            key = "ill"
        elif stem.startswith("zombie_girl_p") and stem.endswith("_naked"):
            key = stem.removeprefix("zombie_girl_").removesuffix("_naked") + "_naked"
        elif stem.startswith("zombie_girl_p"):
            key = stem.removeprefix("zombie_girl_")
        else:
            key = "tex_" + stem
        keys[key] = logical
    write_blank_png(TEX / "empty.png")
    keys["expr_none"] = f"{TEXTURE_ROOT}/empty"
    return keys


def controller_names() -> list[str]:
    return [
        f"{CONTROLLER_PREFIX}.base",
        *(f"{CONTROLLER_PREFIX}.p{i}" for i in range(10)),
        f"{CONTROLLER_PREFIX}.expression",
    ]


def write_render_controllers() -> None:
    controllers = {
        f"{CONTROLLER_PREFIX}.base": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "arrays": {
                "textures": {
                    "Array.base": [
                        "Texture.default",
                        "Texture.naked",
                        "Texture.ill",
                        "Texture.ill",
                    ]
                }
            },
            "textures": [
                "Array.base[q.property('minepreggo:zombie_form') * 2 + "
                "q.property('minepreggo:zombie_naked')]"
            ],
        }
    }
    for stage in range(10):
        controllers[f"{CONTROLLER_PREFIX}.p{stage}"] = {
            "geometry": f"Geometry.p{stage}",
            "materials": [{"*": "Material.default"}],
            "arrays": {
                "textures": {
                    f"Array.p{stage}": [
                        f"Texture.p{stage}",
                        f"Texture.p{stage}_naked",
                    ]
                }
            },
            "textures": [
                f"Array.p{stage}[q.property('minepreggo:zombie_naked')]"
            ],
        }
    controllers[f"{CONTROLLER_PREFIX}.expression"] = {
        "geometry": "Geometry.expression",
        "materials": [{"*": "Material.default"}],
        "arrays": {
            "textures": {
                "Array.expr": [
                    "Texture.expr_none",
                    *(f"Texture.{key}" for key in EXPRESSION_KEYS),
                ]
            }
        },
        "textures": [
            "Array.expr[q.property('minepreggo:zombie_expression')]"
        ],
    }
    # The baby entity only defines the default texture/geometry aliases.
    controllers[f"{CONTROLLER_PREFIX}.baby"] = {
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Texture.default"],
    }
    RC.write_text(
        json.dumps(
            {"format_version": "1.10.0", "render_controllers": controllers},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def update_entity(texture_keys: dict[str, str]) -> None:
    data = json.loads(ENTITY.read_text(encoding="utf-8"))
    desc = data["minecraft:client_entity"]["description"]
    desc["textures"] = texture_keys
    geometry = {
        "default": "geometry.minepreggo.zombie_girl",
        "expression": "geometry.minepreggo.zombie_girl_expression",
    }
    for stage in range(10):
        geometry[f"p{stage}"] = f"geometry.minepreggo.zombie_girl_p{stage}"
    desc["geometry"] = geometry
    desc["render_controllers"] = controller_names()
    animations = desc.setdefault("animations", {})
    animations.pop("body_controller", None)
    for stage in range(10):
        animations[f"body_p{stage}"] = f"animation.minepreggo.zombie_girl.body_p{stage}"
    animations["body_base"] = "animation.minepreggo.zombie_girl.body_base"
    scripts = desc.setdefault("scripts", {})
    scripts["animate"] = [
        name for name in scripts.get("animate", []) if name != "body_controller"
    ]
    ENTITY.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def write_appearance_animations() -> None:
    roots = ["zg_base_root", *(f"zg_p{i}_root" for i in range(10))]
    animations = {}
    for index, selected in enumerate(roots):
        bones = {root: {"scale": [0, 0, 0]} for root in roots}
        bones[selected] = {"scale": [1, 1, 1]}
        name = "body_base" if index == 0 else f"body_p{index - 1}"
        animations[f"animation.minepreggo.zombie_girl.{name}"] = {
            "loop": True,
            "animation_length": 0.05,
            "bones": bones,
        }
    path = RP / "animations/zombie_girl.appearance.animations.json"
    path.write_text(
        json.dumps(
            {"format_version": "1.8.0", "animations": animations},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> int:
    write_geometry()
    texture_keys = copy_textures()
    write_render_controllers()
    write_appearance_animations()
    update_entity(texture_keys)
    print(
        "[import_zombie_girl] base + P0-P9 geometry, "
        f"{len(texture_keys)} textures, {len(controller_names())} adult + 1 baby render controllers"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
