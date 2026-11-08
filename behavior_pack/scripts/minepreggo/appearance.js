/**
 * Minepreggo [Bedrock] — player appearance.
 *
 * The player's own skin is used directly (Texture.default + bP.a/bN/bO UVs).
 * The server drives three independent pose layers, following the working
 * Advoreture gender-pack pattern:
 *   minepreggo:gender -> gender_male / gender_female
 *   minepreggo:chest  -> chest.off / chest.size1..5
 *   minepreggo:belly  -> belly.off / belly.p0..p9
 *
 * Controller names are intentionally custom. The script API call is tried
 * first; if the engine rejects an undefined controller, the /playanimation
 * fallback registers it as a new controller (same fallback the reference pack
 * uses). There is deliberately NO plain playAnimation fallback, because that
 * would silently replace the grouped layer instead of stacking it.
 */
import { world } from "@minecraft/server";

const GENDER_KEY = "minepreggo:gender";
const CHEST_KEY = "minepreggo:chest";
const STAGE_KEY = "minepreggo:stage";
const PREGNANT_KEY = "minepreggo:pregnant";
const SKIN_KEY = "minepreggo:skin";
const SKIN_NAMES = ["default", "predefined"];

const PERSIST_BLEND = 999999;
const lastPose = new Map();

function num(player, key, fallback = 0) {
  try {
    const value = player.getDynamicProperty(key);
    return typeof value === "number" && Number.isFinite(value) ? value : fallback;
  } catch {
    return fallback;
  }
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, Math.trunc(value)));
}

function play(player, animation, controller, force) {
  const key = `${player.id}|${controller}`;
  if (!force && lastPose.get(key) === animation) return;
  lastPose.set(key, animation);

  try {
    const viewers = [...world.getAllPlayers()];
    if (!viewers.some((viewer) => viewer.id === player.id)) viewers.push(player);
    player.playAnimation(animation, {
      players: viewers,
      blendOutTime: PERSIST_BLEND,
      controller,
    });
    return;
  } catch {}

  // Reference behaviour: the command path can register a custom controller
  // even when the script API rejects an undefined controller name.
  try {
    player.runCommand(
      `playanimation @s ${animation} none ${PERSIST_BLEND} "0" ${controller}`
    );
  } catch {
    lastPose.delete(key);
  }
}

function chestAnimation(gender, chest) {
  if (gender !== 1 || chest <= 0) return "animation.minepreggo.player.chest.off";
  return `animation.minepreggo.player.chest.size${Math.min(5, chest)}`;
}

function bellyAnimation(gender, pregnant, stage, skin) {
  if (gender !== 1 || !pregnant) return "animation.minepreggo.player.belly.off";
  return `animation.minepreggo.player.belly.p${Math.min(9, Math.max(0, stage))}_${skin}`;
}

export function refreshAppearance(player, force = false) {
  if (!player || player.typeId !== "minecraft:player") return;
  const gender = num(player, GENDER_KEY, -1) === 1 ? 1 : 0;
  const chest = gender === 1 ? clamp(num(player, CHEST_KEY, 3), 0, 5) : 0;
  const pregnant = gender === 1 && num(player, PREGNANT_KEY, 0) === 1;
  const stage = pregnant ? clamp(num(player, STAGE_KEY, 0), 0, 9) : 0;
  const skin = SKIN_NAMES[clamp(num(player, SKIN_KEY, 0), 0, 1)];

  // Always replay the gender layer. Stage animations write
  // female_body_root=0; a "pregnant -> not pregnant" transition must restore
  // it even when the gender animation would otherwise be cached.
  play(
    player,
    `animation.minepreggo.player.gender_${gender === 1 ? "female" : "male"}_${skin}`,
    "minepreggo:gender",
    true
  );
  play(
    player,
    chestAnimation(gender, chest),
    "minepreggo:chest",
    force
  );
  play(
    player,
    bellyAnimation(gender, pregnant, stage, skin),
    "minepreggo:belly",
    force
  );
}

export function forgetAppearance(playerId) {
  const prefix = `${playerId}|`;
  for (const key of lastPose.keys()) {
    if (key.startsWith(prefix)) lastPose.delete(key);
  }
}
