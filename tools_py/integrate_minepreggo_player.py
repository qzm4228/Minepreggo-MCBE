"""Wire the original Minepreggo player skin modes into the resource pack.

Original logic (lg_0):
  DEFAULT     -> the player's own skin; bP.a/bN/bO
  PREDEFINED  -> gender-based preset; female Alex, male Steve; bP.b/bQ/bR
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(r"H:\Projects\Addons\minepreggo")
RES = ROOT / "resource_pack"
THIRD = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator"
MODES = ("default", "predefined", "predefined_naked")
ALEX = "textures/entity/minepreggo/player/predefined/alex"
STEVE = "textures/entity/minepreggo/player/predefined/steve"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def rename_root(geo: dict, target: str) -> dict:
    for bone in geo.get("bones", []):
        if bone.get("name") in {
            "male_root", "male_own_root", "female_root", "female_own_root",
            "male_default_root", "female_default_root",
            "male_predefined_root", "female_predefined_root",
            "male_predefined_naked_root", "female_predefined_naked_root",
        }:
            bone["name"] = target
        if bone.get("parent") in {
            "male_root", "male_own_root", "female_root", "female_own_root",
            "male_default_root", "female_default_root",
            "male_predefined_root", "female_predefined_root",
            "male_predefined_naked_root", "female_predefined_naked_root",
        }:
            bone["parent"] = target
    return geo


def build_base_geometry() -> None:
    path = RES / "models/entity/player.geo.json"
    data = load(path)
    geos = {geo["description"]["identifier"]: geo for geo in data["minecraft:geometry"]}
    male = copy.deepcopy(
        geos.get("geometry.minepreggo.male_default")
        or geos.get("geometry.minepreggo.male_own")
        or geos["geometry.minepreggo.male"]
    )
    female = copy.deepcopy(
        geos.get("geometry.minepreggo.female_default")
        or geos.get("geometry.minepreggo.female_own")
        or geos["geometry.minepreggo.female"]
    )

    variants = []
    for mode in MODES:
        for gender, source in (("male", male), ("female", female)):
            geo = copy.deepcopy(source)
            identifier = f"geometry.minepreggo.{gender}_{mode}"
            geo["description"]["identifier"] = identifier
            rename_root(geo, f"{gender}_{mode}_root")
            for bone in geo.get("bones", []):
                locators = bone.get("locators")
                if locators and "lead_hold" in locators:
                    locators["lead_hold"] = [-6, 15, 1]
            variants.append(geo)
    data["minecraft:geometry"] = variants
    save(path, data)


def write_render_controllers() -> None:
    controllers = {}
    for name, geometry, texture in (
        ("male_default", "Geometry.male_default", "Texture.default"),
        ("female_default", "Geometry.female_default", "Texture.default"),
        ("male_predefined", "Geometry.male_predefined", "Texture.steve"),
        ("female_predefined", "Geometry.female_predefined", "Texture.alex"),
        ("male_predefined_naked", "Geometry.male_predefined_naked", "Texture.steve_naked"),
        ("female_predefined_naked", "Geometry.female_predefined_naked", "Texture.alex_naked"),
        ("female_body_default", "Geometry.female_body_default", "Texture.default"),
        ("female_body_predefined", "Geometry.female_body_predefined", "Texture.alex_extra"),
        ("female_body_predefined_naked", "Geometry.female_body_predefined_naked", "Texture.alex_extra_naked"),
    ):
        controllers[f"controller.render.minepreggo.player.{name}"] = {
            "geometry": geometry,
            "materials": [{"*": "Material.default"}],
            "textures": [texture],
            "part_visibility": [{"*": True}],
        }
    for mode in MODES:
        for stage in range(10):
            if mode == "default":
                texture = "Texture.default"
            elif mode == "predefined":
                texture = f"Texture.alex_p{stage}_extra"
            else:
                texture = f"Texture.alex_p{stage}_extra_naked"
            controllers[f"controller.render.minepreggo.belly_p{stage}_{mode}"] = {
                "geometry": f"Geometry.belly_p{stage}_{mode}",
                "materials": [{"*": "Material.default"}],
                "textures": [texture],
                "part_visibility": [{"*": True}],
            }
    save(RES / "render_controllers/player_appearance.render_controllers.json", {
        "format_version": "1.10.0",
        "render_controllers": controllers,
    })


def update_entity() -> None:
    path = RES / "entity/player.entity.json"
    data = load(path)
    desc = data["minecraft:client_entity"]["description"]

    textures = desc["textures"]
    for key in list(textures):
        if key in {"male", "female", "female_body", "belly"} or key.startswith("belly_p"):
            textures.pop(key, None)
    textures["default"] = "textures/entity/steve"
    textures["cape"] = "textures/entity/cape_invisible"
    textures["steve"] = f"{STEVE}/steve"
    textures["steve_naked"] = f"{STEVE}/steve_naked"
    textures["alex"] = f"{ALEX}/alex"
    textures["alex_naked"] = f"{ALEX}/alex_naked"
    textures["alex_extra"] = f"{ALEX}/alex_extra"
    textures["alex_extra_naked"] = f"{ALEX}/alex_extra_naked"
    for stage in range(10):
        textures[f"alex_p{stage}_extra"] = f"{ALEX}/alex_p{stage}_extra"
        textures[f"alex_p{stage}_extra_naked"] = f"{ALEX}/alex_p{stage}_extra_naked"

    geometry = desc["geometry"]
    for key in list(geometry):
        if key.startswith(("male_", "female_", "female_body", "belly_p")):
            geometry.pop(key, None)
    geometry.pop("chest", None)
    geometry.pop("belly", None)
    for mode in MODES:
        geometry[f"male_{mode}"] = f"geometry.minepreggo.male_{mode}"
        geometry[f"female_{mode}"] = f"geometry.minepreggo.female_{mode}"
        geometry[f"female_body_{mode}"] = f"geometry.minepreggo.female_body_{mode}"
        for stage in range(10):
            geometry[f"belly_p{stage}_{mode}"] = (
                f"geometry.minepreggo.belly_p{stage}_{mode}"
            )

    animations = desc["animations"]
    for key in list(animations):
        if (
            key.startswith("animation.minepreggo.player.")
            or key.startswith("chest.")
            or key.startswith("chest_")
            or key.startswith("belly.")
            or key.startswith("belly_p")
            or key.startswith("gender_")
            or key.startswith("state_")
        ):
            animations.pop(key)

    names = []
    for mode in MODES:
        names += [f"gender_male_{mode}", f"gender_female_{mode}"]
    names += ["chest.off", *(f"chest.c{i}" for i in range(11)), "belly.off"]
    for mode in MODES:
        names += [f"belly.p{stage}_{mode}" for stage in range(10)]
    for name in names:
        identifier = f"animation.minepreggo.player.{name}"
        animations[identifier] = identifier
        animations[name.replace(".", "_")] = identifier

    controllers = [
        item for item in desc["render_controllers"]
        if "minepreggo" not in json.dumps(item)
    ]
    for controller in (
        "controller.render.minepreggo.player.male_default",
        "controller.render.minepreggo.player.female_default",
        "controller.render.minepreggo.player.male_predefined",
        "controller.render.minepreggo.player.female_predefined",
        "controller.render.minepreggo.player.male_predefined_naked",
        "controller.render.minepreggo.player.female_predefined_naked",
        "controller.render.minepreggo.player.female_body_default",
        "controller.render.minepreggo.player.female_body_predefined",
        "controller.render.minepreggo.player.female_body_predefined_naked",
    ):
        controllers.append({controller: THIRD})
    for mode in MODES:
        for stage in range(10):
            controllers.append({
                f"controller.render.minepreggo.belly_p{stage}_{mode}": THIRD
            })
    desc["render_controllers"] = controllers
    save(path, data)


def main() -> int:
    build_base_geometry()
    write_render_controllers()
    update_entity()
    old = RES / "animations/player_appearance.animations.json"
    if old.exists():
        old.unlink()
    texture = RES / "textures/entity/minepreggo_custom/belly.png"
    if texture.exists():
        texture.unlink()
    print("[integrate_minepreggo_player] default/predefined skin modes wired")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
