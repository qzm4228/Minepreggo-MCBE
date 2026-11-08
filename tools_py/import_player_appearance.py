#!/usr/bin/env python3
"""Build the Minepreggo player appearance from Minepreggo's own models.

Source material:
  * .work/mp_src/dev/dixmk/minepreggo/bP.java  (default-skin body layer bP.a)
  * .work/mp_src/dev/dixmk/minepreggo/bN.java  (default-skin boobs)
  * .work/mp_src/dev/dixmk/minepreggo/bO.java  (P0..P9 default-skin body layers)
  * the player's own 64x64 skin via Texture.default

The previous draft used the Advoreture/PCraft gender pack's chest.geo.json and
belly.geo.json. That was a mistake and those assets are no longer referenced.

Output:
  resource_pack/models/entity/player.geo.json          (male/female base only)
  resource_pack/models/entity/minepreggo_player.geo.json
  resource_pack/animations/minepreggo_player.animations.json
  resource_pack/render_controllers/player_appearance.render_controllers.json
  resource_pack/entity/player.entity.json

Run:
    python tools_py/import_player_appearance.py
"""
from __future__ import annotations

from integrate_minepreggo_player import main as integrate
from minepreggo_player_models import main as generate


if __name__ == "__main__":
    raise SystemExit(generate() or integrate())
