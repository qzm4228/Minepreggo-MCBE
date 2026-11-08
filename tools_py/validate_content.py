#!/usr/bin/env python3
"""Cross-reference the handwritten Bedrock content before packing.

Catches the usual addon mistakes:
  * BP entity without a client entity (and vice versa)
  * client entity referencing a missing texture / geometry / animation /
    render controller / animation controller
  * item icon key missing from item_texture.json
  * missing entity/item names in en_US.lang

Run:
    python tools_py/validate_content.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def collect_keys(folder: Path, root_key: str) -> set[str]:
    keys: set[str] = set()
    for path in folder.rglob("*.json"):
        data = read_json(path)
        if isinstance(data, dict) and isinstance(data.get(root_key), dict):
            keys.update(data[root_key].keys())
    return keys


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    bp_entities = {}
    for path in (BP / "entities").rglob("*.json"):
        data = read_json(path)
        try:
            description = data["minecraft:entity"]["description"]
            bp_entities[description["identifier"]] = description
        except Exception:
            warnings.append(f"cannot read BP entity: {path.relative_to(ROOT)}")

    rp_entities = {}
    for path in (RP / "entity").rglob("*.json"):
        data = read_json(path)
        try:
            rp_entities[data["minecraft:client_entity"]["description"]["identifier"]] = data[
                "minecraft:client_entity"
            ]["description"]
        except Exception:
            warnings.append(f"cannot read client entity: {path.relative_to(ROOT)}")

    geometry_ids = set()
    player_locators: dict[str, str] = {}
    for path in (RP / "models").rglob("*.json"):
        data = read_json(path)
        if not isinstance(data, dict):
            continue
        for geometry in data.get("minecraft:geometry", []):
            identifier = (geometry.get("description") or {}).get("identifier")
            if identifier:
                geometry_ids.add(identifier)
            if not str(identifier or "").startswith("geometry.minepreggo."):
                continue
            for bone in geometry.get("bones", []) or []:
                for name, locator in (bone.get("locators") or {}).items():
                    value = json.dumps(locator, sort_keys=True)
                    previous = player_locators.get(name)
                    if previous is not None and previous != value:
                        errors.append(
                            f"{identifier}: locator '{name}' differs from another "
                            f"simultaneously rendered player geometry"
                        )
                    else:
                        player_locators[name] = value

    animation_ids = collect_keys(RP / "animations", "animations")
    render_controllers = collect_keys(RP / "render_controllers", "render_controllers")
    animation_controllers = collect_keys(RP / "animation_controllers", "animation_controllers")
    animation_controller_keys: set[str] = set()
    for path in (RP / "animation_controllers").rglob("*.json"):
        data = read_json(path) or {}
        for key, value in (data.get("animation_controllers") or {}).items():
            if isinstance(value, dict):
                animation_controller_keys.add(key)

    item_textures = {}
    item_texture_path = RP / "textures" / "item_texture.json"
    if item_texture_path.exists():
        data = read_json(item_texture_path) or {}
        item_textures = data.get("texture_data", {}) or {}

    for identifier in sorted(set(bp_entities) - set(rp_entities)):
        warnings.append(f"BP entity has no client entity: {identifier}")
    for identifier in sorted(set(rp_entities) - set(bp_entities)):
        if identifier != "minecraft:player":
            errors.append(f"client entity has no BP entity: {identifier}")

    for identifier, description in sorted(rp_entities.items()):
        is_player = identifier == "minecraft:player"
        for texture in (description.get("textures") or {}).values():
            if not isinstance(texture, str):
                continue
            if is_player and not texture.startswith("textures/entity/minepreggo"):
                continue
            if not (RP / f"{texture}.png").exists():
                errors.append(f"{identifier}: missing texture {texture}.png")
        for geometry in (description.get("geometry") or {}).values():
            if not isinstance(geometry, str):
                continue
            if is_player and not geometry.startswith("geometry.minepreggo."):
                continue
            if geometry not in geometry_ids:
                errors.append(f"{identifier}: missing geometry {geometry}")
        for animation in (description.get("animations") or {}).values():
            if not isinstance(animation, str):
                continue
            if is_player and not animation.startswith("animation.minepreggo."):
                continue
            if animation in animation_ids or animation in animation_controllers:
                continue
            errors.append(f"{identifier}: missing animation {animation}")
        if description.get("animation_controllers"):
            errors.append(
                f"{identifier}: description.animation_controllers is not valid; "
                "register the controller in description.animations"
            )
        for entry in (description.get("render_controllers") or []):
            names = []
            if isinstance(entry, str):
                names = [entry]
            elif isinstance(entry, dict):
                names = [key for key in entry.keys() if isinstance(key, str)]
            for name in names:
                if is_player and not name.startswith("controller.render.minepreggo."):
                    continue
                if name not in render_controllers:
                    errors.append(f"{identifier}: missing render controller {name}")
        for entry in (description.get("animation_controllers") or []):
            if not isinstance(entry, dict):
                continue
            names = (
                [key for key in entry.keys() if isinstance(key, str)]
                if is_player
                else [value for value in entry.values() if isinstance(value, str)]
            )
            for name in names:
                if is_player and not name.startswith("controller.animation.minepreggo."):
                    continue
                if name not in animation_controllers:
                    errors.append(f"{identifier}: missing animation controller {name}")
        local_short_keys = set((description.get("animations") or {}).keys())
        for entry in (description.get("animation_controllers") or []):
            if isinstance(entry, dict):
                local_short_keys.update(entry.keys())
        scripts = description.get("scripts") or {}
        for entry in scripts.get("animate") or []:
            names = []
            if isinstance(entry, str):
                names = [entry]
            elif isinstance(entry, dict):
                names = [v for v in entry.values() if isinstance(v, str)]
            for name in names:
                if (
                    name in local_short_keys
                    or name in animation_controllers
                    or name in animation_controller_keys
                    or name in animation_ids
                ):
                    continue
                warnings.append(f"{identifier}: scripts.animate '{name}' not found")

    for path in (BP / "items").rglob("*.json"):
        data = read_json(path)
        try:
            item = data["minecraft:item"]["description"]
            identifier = item["identifier"]
            icon = (data["minecraft:item"].get("components") or {}).get("minecraft:icon") or {}
            if isinstance(icon, dict):
                if "texture" in icon:
                    errors.append(
                        f"{identifier}: minecraft:icon.texture is invalid; use a string "
                        "or minecraft:icon.textures.default"
                    )
                texture = (icon.get("textures") or {}).get("default")
            else:
                texture = icon
            if texture and texture not in item_textures:
                errors.append(f"{identifier}: icon key not in item_texture.json: {texture}")
        except Exception:
            warnings.append(f"cannot read item: {path.relative_to(ROOT)}")

    lang_path = RP / "texts" / "en_US.lang"
    lang = lang_path.read_text(encoding="utf-8") if lang_path.exists() else ""
    for identifier in sorted(bp_entities):
        if f"entity.{identifier}.name=" not in lang:
            warnings.append(f"missing en_US name: entity.{identifier}.name")
    for path in (BP / "items").rglob("*.json"):
        data = read_json(path)
        try:
            identifier = data["minecraft:item"]["description"]["identifier"]
        except Exception:
            continue
        if f"item.{identifier}=" not in lang and f"item.{identifier}.name=" not in lang:
            warnings.append(f"missing en_US name: item.{identifier}")

    for message in errors:
        print(f"[validate_content] ERROR {message}")
    for message in warnings:
        print(f"[validate_content] WARN  {message}")
    print(
        f"[validate_content] {len(errors)} errors, {len(warnings)} warnings "
        f"({len(bp_entities)} entities, {len(rp_entities)} client entities)"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
