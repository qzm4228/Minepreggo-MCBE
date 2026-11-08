#!/usr/bin/env python3
"""Import the NoN default content pack into the Minepreggo source tree.

This is the M0.5 content bridge: it turns the parts of the NoN pack we need for
the first vertical slice into Bedrock assets.

Input : jar/needsofnature/needs_of_nature_default_packv1.3.0.zip
Output:
  resource_pack/models/entity/zombie_girl.geo.json
  resource_pack/animations/zombie_girl.animations.json
  resource_pack/textures/entity/minepreggo_custom/zombie_girl.png

The source pack is CC BY-NC-SA (NoN 1.5.3 notice) / older release terms for the
1.3.0 pack; this project is private/non-commercial.

Run:
    python tools_py/import_nonpack.py
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "jar" / "needsofnature" / "needs_of_nature_default_packv1.3.0.zip"
RP = ROOT / "resource_pack"

GEO_SRC = "assets/animationframework/geckolib/models/entity/player.f.geo.json"
SEX_ANIM = "assets/animationframework/geckolib/animations/afw/playermplayer/playermplayer.p1_actor1.animation.json"
PEAK_ANIM = "assets/animationframework/geckolib/animations/afw/playerf_manual_peak/playerf_manual_peak.p1.animation.json"
SKIN_SRC = RP / "textures" / "entity" / "minepreggo" / "preggo" / "zombie" / "zombie_girl.png"
SKIN_DST = RP / "textures" / "entity" / "minepreggo_custom" / "zombie_girl.png"


def convert_key(value):
    """GeckoLib keyframe -> Bedrock keyframe (drop easing, unwrap vector)."""
    if isinstance(value, dict):
        if "vector" in value:
            return value["vector"]
        if "pre" in value or "post" in value:
            out = {}
            for key in ("pre", "post"):
                if key in value:
                    out[key] = convert_key(value[key])
            if "lerp_mode" in value:
                out["lerp_mode"] = value["lerp_mode"]
            return out
    return value


def convert_animation(source: dict, bedrock_name: str) -> dict:
    animations = source.get("animations") or {}
    if not animations:
        raise SystemExit("animation file has no animations")
    key = next(iter(animations))
    anim = animations[key]
    bones = {}
    for bone, channels in (anim.get("bones") or {}).items():
        # The NoN clip aligns two actors by moving the root; we play it on a
        # single partner, so keep the model at the entity origin.
        if bone == "root":
            continue
        converted = {}
        for channel in ("rotation", "position", "scale"):
            if channel in channels:
                converted[channel] = {
                    str(t): convert_key(v) for t, v in channels[channel].items()
                }
        if converted:
            bones[bone] = converted
    return {
        "format_version": "1.8.0",
        "animations": {
            bedrock_name: {
                "loop": anim.get("loop", True),
                "animation_length": anim.get("animation_length", 1.0),
                "bones": bones,
            }
        },
    }


def make_idle_walk() -> dict:
    return {
        "format_version": "1.8.0",
        "animations": {
            "animation.minepreggo.zombie_girl.idle": {
                "loop": True,
                "animation_length": 2.0,
                "bones": {
                    "head": {"rotation": {"0.0": [0, 0, 0], "1.0": [0, 3, 0], "2.0": [0, 0, 0]}},
                    "rightarm": {"rotation": {"0.0": [0, 0, 0], "1.0": [3, 0, 0], "2.0": [0, 0, 0]}},
                    "leftarm": {"rotation": {"0.0": [0, 0, 0], "1.0": [-3, 0, 0], "2.0": [0, 0, 0]}},
                },
            },
            "animation.minepreggo.zombie_girl.walk": {
                "loop": True,
                "animation_length": 1.0,
                "bones": {
                    "rightarm": {"rotation": {"0.0": [0, 0, 0], "0.5": [30, 0, 0], "1.0": [0, 0, 0]}},
                    "leftarm": {"rotation": {"0.0": [0, 0, 0], "0.5": [-30, 0, 0], "1.0": [0, 0, 0]}},
                    "rightleg": {"rotation": {"0.0": [0, 0, 0], "0.5": [-30, 0, 0], "1.0": [0, 0, 0]}},
                    "leftleg": {"rotation": {"0.0": [0, 0, 0], "0.5": [30, 0, 0], "1.0": [0, 0, 0]}},
                },
            },
        },
    }


def main() -> int:
    if not PACK.exists():
        raise SystemExit(f"missing pack: {PACK}")
    (RP / "models" / "entity").mkdir(parents=True, exist_ok=True)
    (RP / "animations").mkdir(parents=True, exist_ok=True)
    SKIN_DST.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(PACK) as zf:
        geo = json.loads(zf.read(GEO_SRC).decode("utf-8"))
        for geometry in geo.get("minecraft:geometry", []):
            geometry.setdefault("description", {})["identifier"] = "geometry.minepreggo.zombie_girl"
        (RP / "models" / "entity" / "zombie_girl.geo.json").write_text(
            json.dumps(geo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        sex = convert_animation(
            json.loads(zf.read(SEX_ANIM).decode("utf-8")),
            "animation.minepreggo.zombie_girl.sex_p1",
        )
        peak = convert_animation(
            json.loads(zf.read(PEAK_ANIM).decode("utf-8")),
            "animation.minepreggo.zombie_girl.sex_peak",
        )

    animations = make_idle_walk()
    animations["animations"].update(sex["animations"])
    animations["animations"].update(peak["animations"])
    (RP / "animations" / "zombie_girl.animations.json").write_text(
        json.dumps(animations, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 128x128 Java/HD skin -> 64x64 Bedrock player-layout skin.
    try:
        from PIL import Image

        if SKIN_SRC.exists():
            image = Image.open(SKIN_SRC).convert("RGBA")
            if image.size != (64, 64):
                image = image.resize((64, 64), Image.Resampling.NEAREST)
            image.save(SKIN_DST)
            print(f"[import_nonpack] skin -> {SKIN_DST}")
        else:
            print(f"[import_nonpack] skin source missing: {SKIN_SRC}")
    except ImportError:
        print("[import_nonpack] Pillow not installed; copy a 64x64 skin manually")

    print("[import_nonpack] geo    -> resource_pack/models/entity/zombie_girl.geo.json")
    print("[import_nonpack] anims  -> resource_pack/animations/zombie_girl.animations.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
