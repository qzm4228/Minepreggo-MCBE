"""Parse Minepreggo's default-skin Java player models into Bedrock geometry.

The default-skin path uses the player's own 64x64 skin directly:

  bP.a  -> female body       (64x64 player skin)
  bN    -> base boobs        (64x64 player skin)
  bO    -> P0..P9 body/belly/boobs/butt layers (64x64 player skin)

This module extracts the CubeListBuilder/PartPose data and writes Bedrock
geometry + appearance animations. It does not read the PCraft gender pack.
"""
from __future__ import annotations

import copy
import json
import math
import re
from pathlib import Path

SRC = Path(r"H:\Projects\Addons\minepreggo\.work\mp_src\dev\dixmk\minepreggo")
OUT_GEO = Path(r"H:\Projects\Addons\minepreggo\resource_pack\models\entity\minepreggo_player.geo.json")
OUT_ANIM = Path(r"H:\Projects\Addons\minepreggo\resource_pack\animations\minepreggo_player.animations.json")

SKINS = ("own", "steve", "alex")
MODE_NAMES = ("default", "predefined", "predefined_naked")

# Java humanoid Y points down from the shoulder line at y=24; Bedrock Y points
# up from the feet. build_geometry mirrors the axis and converts radians to
# degrees. Y_OFFSET is retained for compatibility with old call sites only.
Y_OFFSET = 12.0

PART_RE = re.compile(
    r"(?:(?:PartDefinition\s+)?(\w+)\s*=\s*)?(\w+)\.m_171599_\(\"([^\"]+)\",\s*"
    r"CubeListBuilder\.m_171558_\(\)",
    re.S,
)
POSE_RE = re.compile(r"PartPose\.(m_171423_|m_171419_)\(([^;]*?)\)", re.S)


def read(name: str) -> str:
    return (SRC / name).read_text(encoding="utf-8", errors="replace")


def method_body(text: str, method: str) -> str:
    match = re.search(
        rf"(?:public|protected|private)\s+static\s+[\w<>\[\]]+\s+{re.escape(method)}\s*\(",
        text,
    )
    if not match:
        raise ValueError(f"method {method} not found")
    brace = text.find("{", match.end())
    if brace < 0:
        raise ValueError(f"method {method} has no body")
    depth = 0
    for index in range(brace, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[brace + 1 : index]
    raise ValueError(f"method {method} is not closed")


def split_top_level(text: str, start: int) -> tuple[str, int]:
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return text[start:i], i + 1
        elif ch == "," and depth == 0 and text.startswith(" PartPose.", i + 1):
            return text[start:i], i + 1
        i += 1
    return text[start:], len(text)


def parse_pose(text: str, kind: str, args: str) -> tuple[list[float], list[float]]:
    values = []
    for value in args.split(","):
        value = value.strip()
        if not value:
            continue
        value = value.replace("(float)", "").strip().rstrip("f")
        values.append(float(value))
    if kind == "m_171419_":
        values = [*values, 0.0, 0.0, 0.0]
    if len(values) < 6:
        values += [0.0] * (6 - len(values))
    return values[0:3], values[3:6]


TOKEN_RE = re.compile(
    r"m_171514_\((\d+),\s*(\d+)\)"
    r"|m_171480_\(\)"
    r"|m_171555_\((true|false)\)"
    r"|m_171488_\(([-\d.]+)f?,\s*([-\d.]+)f?,\s*([-\d.]+)f?,\s*"
    r"([-\d.]+)f?,\s*([-\d.]+)f?,\s*([-\d.]+)f?"
    r"(?:,\s*new CubeDeformation\(([-\d.]+)f?\))?\)"
)


def parse_cubes(expr: str) -> list[dict]:
    cubes = []
    uv = [0, 0]
    mirror = False
    for m in TOKEN_RE.finditer(expr):
        if m.group(0).startswith("m_171480_"):
            mirror = True
        elif m.group(1):
            uv = [int(m.group(1)), int(m.group(2))]
        elif m.group(3):
            mirror = m.group(3) == "true"
        else:
            x, y, z, sx, sy, sz = [float(m.group(i)) for i in range(4, 10)]
            inflate = float(m.group(10)) if m.group(10) is not None else 0.0
            cube = {
                "origin": [x, y, z],
                "size": [sx, sy, sz],
                "uv": list(uv),
                "inflate": inflate,
            }
            if mirror:
                cube["mirror"] = True
            cubes.append(cube)
    return cubes


def parse_parts(text: str, aliases: dict[str, str] | None = None) -> dict[str, dict]:
    """Parse all m_171599_ part definitions in a method body."""
    parts: dict[str, dict] = {}
    pos = 0
    while True:
        m = PART_RE.search(text, pos)
        if not m:
            break
        var, parent_var, name = m.group(1), m.group(2), m.group(3)
        # find the matching PartPose after the cube builder
        cube_start = m.end()
        cube_expr, pose_start = split_top_level(text, cube_start)
        pose_m = re.match(r"\s*PartPose\.(m_171423_|m_171419_)\(", text[pose_start:])
        if not pose_m:
            pos = m.end()
            continue
        pose_open = pose_start + pose_m.end()
        pose_args, _ = split_top_level(text, pose_open)
        translation, rotation = parse_pose(text, pose_m.group(1), pose_args)
        parts[name] = {
            "var": var or None,
            "parent_var": parent_var,
            "translation": translation,
            "rotation": rotation,
            "cubes": parse_cubes(cube_expr),
        }
        pos = pose_open

    # resolve parent names
    var_to_name = {p["var"]: name for name, p in parts.items() if p.get("var")}
    for part in parts.values():
        parent_var = part.get("parent_var")
        part["parent"] = (
            var_to_name.get(parent_var)
            or (aliases or {}).get(parent_var)
            or ("body" if parent_var.endswith("2") else "root")
        )
    return parts


def body_part(method: str = "a") -> dict:
    """bP.b — the female body layer (64x128)."""
    body = method_body(read("bP.java"), method)
    parts = parse_parts(body)
    return parts["body"]


def parse_layer(method: str, file_name: str) -> dict[str, dict]:
    body = method_body(read(file_name), method)
    return parse_parts(body)


def flatten_tree(parts: dict[str, dict], root_name: str) -> tuple[list[str], dict[str, dict]]:
    """Return bones in parent-first order and a name->bone map."""
    order: list[str] = []
    seen: set[str] = set()

    def visit(name: str):
        if name in seen or name not in parts:
            return
        seen.add(name)
        order.append(name)
        for child, part in parts.items():
            if part.get("parent") == name:
                visit(child)

    visit(root_name)
    return order, {name: parts[name] for name in order}


def build_geometry(identifier: str, parts: dict[str, dict], root_name: str,
                   wrapper: str, texture_size=(64, 64), root_y: float = 24.0) -> dict:
    """Build Bedrock geometry from Java part data.

    Java humanoid model Y points DOWN from the shoulder/root line at y=24.
    Bedrock Y points UP from the feet. The conversion is therefore:
      bedrock_pivot_y = 24 - java_absolute_y
      bedrock_cube_bottom = pivot_y - (cube_local_y + cube_height)
      bedrock_rotation = [-rx, ry, -rz]
    This keeps the body segments, boobs and belly in the correct vertical
    order instead of simply shifting everything by +12.
    """
    order, selected = flatten_tree(parts, root_name)
    pivots: dict[str, list[float]] = {wrapper: [0.0, 0.0, 0.0]}
    java_y: dict[str, float] = {wrapper: 0.0}
    bones: list[dict] = [{"name": wrapper, "pivot": [0.0, 0.0, 0.0]}]

    for name in order:
        part = selected[name]
        parent = part.get("parent") if part.get("parent") in selected else wrapper
        parent_pivot = pivots.get(parent, [0.0, 0.0, 0.0])
        parent_java_y = java_y.get(parent, 0.0)
        tx, ty, tz = part["translation"]
        absolute_y = parent_java_y + ty
        pivot = [parent_pivot[0] + tx, root_y - absolute_y, parent_pivot[2] + tz]
        pivots[name] = pivot
        java_y[name] = absolute_y
        bone = {
            "name": name,
            "parent": parent,
            "pivot": pivot,
        }
        rx, ry, rz = part["rotation"]
        if any(abs(v) > 1e-6 for v in (rx, ry, rz)):
            # Java PartPose angles are radians; Bedrock bone rotations are
            # degrees. Mirroring Y also flips the X/Z rotation signs.
            bone["rotation"] = [
                -math.degrees(rx),
                math.degrees(ry),
                -math.degrees(rz),
            ]
        cubes = []
        for cube in part["cubes"]:
            ox, oy, oz = cube["origin"]
            sx, sy, sz = cube["size"]
            item = {
                "origin": [pivot[0] + ox, pivot[1] - (oy + sy), pivot[2] + oz],
                "size": cube["size"],
                "uv": cube["uv"],
            }
            if cube.get("inflate"):
                item["inflate"] = cube["inflate"]
            if cube.get("mirror"):
                item["mirror"] = True
            cubes.append(item)
        if cubes:
            bone["cubes"] = cubes
        bones.append(bone)

    return {
        "description": {
            "identifier": identifier,
            "texture_width": texture_size[0],
            "texture_height": texture_size[1],
            "visible_bounds_width": 3,
            "visible_bounds_height": 3.5,
            "visible_bounds_offset": [0, 1.25, 0],
        },
        "bones": bones,
    }


def attach_to_skeleton(geo: dict, wrapper: str, top: str) -> dict:
    """Attach an add-on geometry to the vanilla root/waist/body skeleton.

    The player animation controller animates bones named root/waist/body. A
    separate render-controller geometry only follows those animations when it
    contains the same bone names, so the body layer and each belly layer get a
    small matching skeleton.
    """
    bones = geo["bones"]
    by_name = {bone["name"]: bone for bone in bones}
    top_bone = by_name[top]

    root = {"name": "root", "parent": wrapper, "pivot": [0.0, 0.0, 0.0]}
    waist = {"name": "waist", "parent": "root", "pivot": [0.0, 12.0, 0.0]}

    if top == "body":
        body = top_bone
        body["parent"] = "waist"
        body["pivot"] = [0.0, 24.0, 0.0]
        rest = [b for b in bones if b["name"] not in (wrapper, "body_root", "body")]
        geo["bones"] = [{"name": wrapper, "pivot": [0.0, 0.0, 0.0]}, root, waist, body, *rest]
    else:
        body = {"name": "body", "parent": "waist", "pivot": [0.0, 24.0, 0.0]}
        top_bone["parent"] = "body"
        rest = [b for b in bones if b["name"] not in (wrapper, top)]
        geo["bones"] = [{"name": wrapper, "pivot": [0.0, 0.0, 0.0]}, root, waist, body, top_bone, *rest]
    return geo


def build_stage_geometry(stage: int, parts: dict[str, dict], body: dict,
                         mode: str = "default", texture_size=(64, 64)) -> dict:
    """Build a full pregnancy body for one skin mode."""
    wrapper = f"belly_p{stage}_{mode}_root"
    body_parts = {"body": body}
    all_parts = dict(parts)
    all_parts["body"] = body
    order, _ = flatten_tree(all_parts, "body")
    for name in order:
        if name != "body":
            body_parts[name] = all_parts[name]
    body["parent"] = "body_root"
    geo = build_geometry(
        f"geometry.minepreggo.belly_p{stage}_{mode}", body_parts, "body",
        wrapper, texture_size,
    )
    attach_to_skeleton(geo, wrapper, "body")

    for leg_name, bedrock_name in (("right_leg", "rightLeg"), ("left_leg", "leftLeg")):
        if leg_name not in parts:
            continue
        leg_parts = {}
        order, _ = flatten_tree(parts, leg_name)
        for name in order:
            leg_parts[name] = parts[name]
        leg_geo = build_geometry(
            "geometry.temp_leg", leg_parts, leg_name, "temp_leg_root",
            texture_size,
        )
        for bone in leg_geo["bones"]:
            if bone["name"] == "temp_leg_root":
                continue
            if bone["name"] == leg_name:
                bone["name"] = bedrock_name
                bone["parent"] = "root"
            elif bone.get("parent") == leg_name:
                bone["parent"] = bedrock_name
            geo["bones"].append(bone)

    for bone in geo["bones"]:
        if bone["name"] == "body":
            for cube in bone.get("cubes", []):
                inflate = float(cube.get("inflate", 0.0))
                if inflate >= 0.0:
                    cube["inflate"] = max(0.01, inflate + 0.01)
    return geo


def collect_belly(parts: dict[str, dict], method: str) -> dict[str, dict]:
    """Return the belly subtree from a bR method, rooted at 'belly'."""
    body = method_body(read("bR.java"), method)
    parsed = parse_parts(body)
    # 'body' is the virtual bP.b part (no cubes in this method); keep its children.
    if "belly" not in parsed:
        raise ValueError(f"no belly in bR.{method}")
    # Build a synthetic root body with the belly and its children.
    synthetic = {
        "belly": {
            "var": parsed["belly"].get("var"),
            "parent_var": "body",
            "parent": "body",
            "translation": parsed["belly"]["translation"],
            "rotation": parsed["belly"]["rotation"],
            "cubes": parsed["belly"]["cubes"],
        }
    }
    for name, part in parsed.items():
        if name == "belly":
            continue
        # keep only descendants of belly
        parent = part.get("parent")
        chain = []
        cur = name
        while cur in parsed and cur != "belly":
            chain.append(cur)
            cur = parsed[cur].get("parent")
        if cur == "belly":
            synthetic[name] = part
            synthetic[name]["parent"] = parent
    # Ensure parents exist; missing parents fall back to body.
    for part in synthetic.values():
        if part.get("parent") not in synthetic:
            part["parent"] = "belly" if part is not synthetic.get("belly") else "body"
    return synthetic


def main() -> int:
    modes = {
        "default": {
            "body": "a",
            "boobs": ("aF", "bN.java"),
            "stage": "bO.java",
            "texture": (64, 64),
        },
        "predefined": {
            "body": "b",
            "boobs": ("aF", "bQ.java"),
            "stage": "bR.java",
            "texture": (64, 128),
        },
        "predefined_naked": {
            "body": "b",
            "boobs": ("aF", "bQ.java"),
            "stage": "bR.java",
            "texture": (64, 128),
        },
    }
    methods = ["aQ", "aR", "aS", "aT", "aU", "aV", "aW", "aX", "aY", "aZ"]
    geometries = []
    for mode, config in modes.items():
        body = body_part(config["body"])
        boobs = parse_layer(*config["boobs"])
        body_parts = {"body": body}
        body_parts.update(boobs)
        body_parts["body"]["parent"] = "body_root"
        wrapper = f"female_body_{mode}_root"
        body_geo = build_geometry(
            f"geometry.minepreggo.female_body_{mode}",
            body_parts, "body", wrapper, config["texture"],
        )
        attach_to_skeleton(body_geo, wrapper, "body")
        for bone in body_geo["bones"]:
            if bone["name"] == "body":
                for cube in bone.get("cubes", []):
                    inflate = float(cube.get("inflate", 0.0))
                    if inflate >= 0.0:
                        cube["inflate"] = max(0.01, inflate + 0.01)
        geometries.append(body_geo)

        for stage, method in enumerate(methods):
            parts = parse_layer(method, config["stage"])
            geo = build_stage_geometry(
                stage, parts, copy.deepcopy(body), mode, config["texture"]
            )
            geometries.append(geo)

    OUT_GEO.parent.mkdir(parents=True, exist_ok=True)
    OUT_GEO.write_text(
        json.dumps({"format_version": "1.12.0", "minecraft:geometry": geometries},
                   indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    base_roots = [
        f"{gender}_{mode}_root"
        for gender in ("male", "female")
        for mode in MODE_NAMES
    ]
    body_roots = [f"female_body_{mode}_root" for mode in MODE_NAMES]
    stage_roots = [
        f"belly_p{stage}_{mode}_root"
        for mode in MODE_NAMES
        for stage in range(10)
    ]

    animations: dict[str, dict] = {}
    for mode in MODE_NAMES:
        for gender in ("male", "female"):
            bones = {root: {"scale": [0, 0, 0]} for root in base_roots}
            bones.update({root: {"scale": [0, 0, 0]} for root in body_roots})
            bones.update({root: {"scale": [0, 0, 0]} for root in stage_roots})
            bones[f"{gender}_{mode}_root"] = {"scale": [1, 1, 1]}
            if gender == "female":
                bones[f"female_body_{mode}_root"] = {"scale": [1, 1, 1]}
            animations[f"animation.minepreggo.player.gender_{gender}_{mode}"] = {
                "loop": True,
                "animation_length": 0.05,
                "bones": bones,
            }

    animations["animation.minepreggo.player.belly.off"] = {
        "loop": True,
        "animation_length": 0.05,
        "bones": {root: {"scale": [0, 0, 0]} for root in stage_roots},
    }
    for mode in MODE_NAMES:
        for stage in range(10):
            bones = {root: {"scale": [0, 0, 0]} for root in body_roots}
            bones.update({root: {"scale": [0, 0, 0]} for root in stage_roots})
            bones[f"belly_p{stage}_{mode}_root"] = {"scale": [1, 1, 1]}
            animations[f"animation.minepreggo.player.belly.p{stage}_{mode}"] = {
                "loop": True,
                "animation_length": 0.05,
                "bones": bones,
            }

    animations["animation.minepreggo.player.chest.off"] = {
        "loop": True,
        "animation_length": 0.05,
        "bones": {"boobs": {"scale": [0, 0, 0]}},
    }
    for index in range(11):
        scale = round(0.8 + 0.05 * index, 2)
        animations[f"animation.minepreggo.player.chest.c{index}"] = {
            "loop": True,
            "animation_length": 0.05,
            "bones": {"boobs": {"scale": [scale, scale, scale]}},
        }

    OUT_ANIM.parent.mkdir(parents=True, exist_ok=True)
    OUT_ANIM.write_text(
        json.dumps({"format_version": "1.8.0", "animations": animations},
                   indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("[minepreggo_player_models] default + predefined(dressed/naked) body/stages + animations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
