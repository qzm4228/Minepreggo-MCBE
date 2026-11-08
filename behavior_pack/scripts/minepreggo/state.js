/**
 * Minepreggo [Bedrock] — core state: gender, pregnancy, birth, offspring.
 *
 * All persistent data lives on dynamic properties so it survives reloads.
 * Real time (Date.now) is used for gestation/cooldown so an offline server
 * still yields the correct result on the next tick.
 */
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { refreshAppearance } from "./appearance.js";

export const GESTATION_MS = 180000; // 3 minutes (test-friendly; tune later)
export const GROWTH_DAYS = 30; // in-game days until offspring become adults
export const TICKS_PER_DAY = 24000;
// Fallback only when the world exposes neither day nor absolute time.
export const GROWTH_REAL_MS = GROWTH_DAYS * 20 * 60 * 1000;
export const COOLDOWN_MS = 60000;
export const CONCEPTION_CHANCE = 1.0; // first slice: guaranteed for testing

export const KEYS = {
  gender: "minepreggo:gender",
  pregnant: "minepreggo:pregnant",
  stage: "minepreggo:stage",
  count: "minepreggo:count",
  species: "minepreggo:species",
  due: "minepreggo:due",
  father: "minepreggo:father",
  lastHud: "minepreggo:last_hud",
  kit: "minepreggo:kit",
  cooldown: "minepreggo:cooldown",
  skin: "minepreggo:skin",
  relation: "minepreggo:relation",
  bornAt: "minepreggo:born_at",
  bornDay: "minepreggo:born_day",
  bornTick: "minepreggo:born_tick",
  family: "minepreggo:family",
};

function has(entity, key) {
  try {
    return entity.getDynamicProperty(key) !== undefined;
  } catch {
    return false;
  }
}

export function getWorldDay() {
  try {
    const day = world.getDay();
    return typeof day === "number" && day >= 0 ? day : -1;
  } catch {
    return -1;
  }
}

export function getWorldTick() {
  try {
    const tick = world.getAbsoluteTime();
    return typeof tick === "number" && tick >= 0 ? tick : -1;
  } catch {
    return -1;
  }
}

function num(entity, key, fallback = 0) {
  try {
    const value = entity.getDynamicProperty(key);
    return typeof value === "number" && Number.isFinite(value) ? value : fallback;
  } catch {
    return fallback;
  }
}

function text(entity, key, fallback = "") {
  try {
    const value = entity.getDynamicProperty(key);
    return typeof value === "string" ? value : fallback;
  } catch {
    return fallback;
  }
}

function set(entity, key, value) {
  try {
    entity.setDynamicProperty(key, value);
  } catch {
    // entity unloaded / invalid
  }
}

export function getGender(player) {
  return Math.trunc(num(player, KEYS.gender, -1));
}

export function setGender(player, gender) {
  set(player, KEYS.gender, gender);
  refreshAppearance(player, true);
}

export function genderName(gender) {
  return gender === 0 ? "男性" : gender === 1 ? "女性" : "未选择";
}

export function getRelation(player) {
  return Math.trunc(num(player, KEYS.relation, 0));
}

export function setRelation(player, value) {
  set(player, KEYS.relation, Math.max(-100, Math.min(100, Math.trunc(value))));
}

export function isPregnant(player) {
  return num(player, KEYS.pregnant, 0) === 1;
}

export function getPregnancyStage(player) {
  return Math.max(0, Math.min(9, Math.trunc(num(player, KEYS.stage, 0))));
}

export function getPregnancyCount(player) {
  return Math.max(1, Math.trunc(num(player, KEYS.count, 1)));
}

export function getPregnancySpecies(player) {
  return text(player, KEYS.species, "zombie_girl");
}

export function getDue(player) {
  return num(player, KEYS.due, 0);
}

export function showGenderForm(player, retries = 3) {
  return new ActionFormData()
    .title("Minepreggo")
    .body("选择你的角色性别。\n\n女性可以怀孕；男性不会怀孕。\n之后可用 /scriptevent minepreggo:gender 修改。")
    .button("女性")
    .button("男性")
    .show(player)
    .then((result) => {
      if (result.canceled) {
        // The player can still be on the loading screen when the first form is
        // shown. Retry only for the "busy" reason; a deliberate close is final.
        if (String(result.cancelationReason ?? "").includes("Busy") && retries > 0) {
          system.runTimeout(() => {
            try {
              if (getGender(player) < 0) showGenderForm(player, retries - 1);
            } catch {}
          }, 40);
        } else if (getGender(player) < 0) {
          // Original menu close behaviour: default to male + default skin.
          setGender(player, 0);
          set(player, KEYS.skin, 0);
          refreshAppearance(player, true);
        }
        return;
      }
      setGender(player, result.selection === 0 ? 1 : 0);
      player.sendMessage(`§d[Minepreggo] 性别已设为${genderName(getGender(player))}。`);
      giveKit(player);
      system.runTimeout(() => showSkinForm(player), 20);
    })
    .catch(() => {
      if (retries > 0) {
        system.runTimeout(() => {
          try {
            if (getGender(player) < 0) showGenderForm(player, retries - 1);
          } catch {}
        }, 40);
      }
    });
}

export function showSkinForm(player) {
  const current = Math.max(0, Math.min(1, Math.trunc(num(player, KEYS.skin, 0))));
  const label = (value, text) => `${current === value ? "§a✔ " : ""}${text}`;
  return new ActionFormData()
    .title("Minepreggo · 皮肤")
    .body("选择皮肤类型：\n\n默认：使用玩家自己的皮肤。\n预设：女性使用 Alex，男性使用 Steve。")
    .button(label(0, "默认（玩家自己的皮肤）"))
    .button(label(1, "预设（女性 Alex / 男性 Steve）"))
    .button("§7关闭")
    .show(player)
    .then((result) => {
      if (result.canceled) return;
      if (result.selection === 0 || result.selection === 1) {
        set(player, KEYS.skin, result.selection);
        refreshAppearance(player, true);
        const names = ["默认（玩家皮肤）", "预设（女性 Alex / 男性 Steve）"];
        player.sendMessage(`§d[Minepreggo] 皮肤：${names[result.selection]}`);
      }
    })
    .catch(() => {});
}

export function giveKit(player) {
  if (num(player, KEYS.kit, 0) === 1) return;
  set(player, KEYS.kit, 1);
  try {
    const container = player.getComponent("minecraft:inventory")?.container;
    container?.addItem(new ItemStack("minepreggo:interaction_wand", 1));
    container?.addItem(new ItemStack("minepreggo:zombie_girl_spawn_egg", 2));
    player.sendMessage("§d[Minepreggo] 给你一个互动道具和 2 个僵尸娘生成蛋。");
  } catch (error) {
    player.sendMessage(`§c[Minepreggo] 发放道具失败：${error}`);
  }
}

export function startPregnancy(player, species, count) {
  set(player, KEYS.pregnant, 1);
  set(player, KEYS.stage, 0);
  set(player, KEYS.count, Math.max(1, Math.min(16, Math.trunc(count))));
  set(player, KEYS.species, species);
  set(player, KEYS.due, Date.now() + GESTATION_MS);
  set(player, KEYS.lastHud, 0);
  refreshAppearance(player, true);
  player.sendMessage(
    `§d[妊娠] 你怀孕了：${species} × ${Math.max(1, Math.trunc(count))}。` +
      `约 ${Math.round(GESTATION_MS / 60000)} 分钟后分娩。`
  );
  try {
    player.playSound("minepreggo.belly_touch", { volume: 1, pitch: 0.9 });
  } catch {}
}

export function clearPregnancy(player) {
  set(player, KEYS.pregnant, 0);
  set(player, KEYS.stage, 0);
  set(player, KEYS.count, 0);
  set(player, KEYS.species, "");
  set(player, KEYS.due, 0);
  refreshAppearance(player, true);
}

export function tryConceive(mother, father, species) {
  if (!mother || getGender(mother) !== 1) return false;
  if (Math.random() > CONCEPTION_CHANCE) return false;
  const count = 1 + Math.floor(Math.random() * 3);
  startPregnancy(mother, species, count);
  set(mother, KEYS.father, father?.id ?? "");
  return true;
}

export function birth(player) {
  if (!isPregnant(player)) return;
  const count = getPregnancyCount(player);
  let spawned = 0;
  for (let i = 0; i < count; i++) {
    const angle = Math.random() * Math.PI * 2;
    const radius = 0.8 + Math.random() * 0.8;
    try {
      const baby = player.dimension.spawnEntity("minepreggo:zombie_girl_baby", {
        x: player.location.x + Math.cos(angle) * radius,
        y: player.location.y + 0.1,
        z: player.location.z + Math.sin(angle) * radius,
      });
      if (baby) {
        baby.setDynamicProperty(KEYS.bornAt, Date.now());
        const day = getWorldDay();
        if (day >= 0) baby.setDynamicProperty(KEYS.bornDay, day);
        const tick = getWorldTick();
        if (tick >= 0) baby.setDynamicProperty(KEYS.bornTick, Math.max(1, tick));
        baby.setDynamicProperty(KEYS.family, player.id);
        spawned++;
      }
    } catch {}
  }
  clearPregnancy(player);
  player.sendMessage(`§d[分娩] 你生下了 ${spawned} 个僵尸娘宝宝。`);
  try {
    player.playSound("minepreggo.player_birth_1", { volume: 1, pitch: 1 });
  } catch {}
  player.onScreenDisplay.setActionBar("§d分娩完成");
}

export function setPregnancyProgress(player, stage) {
  if (!isPregnant(player)) return false;
  const clamped = Math.max(0, Math.min(9, Math.trunc(stage)));
  const remaining = GESTATION_MS * (1 - clamped / 10);
  set(player, KEYS.stage, clamped);
  set(player, KEYS.due, Date.now() + Math.max(1000, remaining));
  refreshAppearance(player, true);
  return true;
}

export function tickPregnancies() {
  const now = Date.now();
  for (const player of world.getPlayers()) {
    if (!isPregnant(player)) continue;
    const due = getDue(player);
    if (!due) {
      set(player, KEYS.due, now + GESTATION_MS);
      continue;
    }
    if (now >= due) {
      birth(player);
      continue;
    }
    const progress = Math.max(0, Math.min(1, 1 - (due - now) / GESTATION_MS));
    const stage = Math.min(9, Math.floor(progress * 10));
    const changed = stage !== getPregnancyStage(player);
    if (changed) {
      set(player, KEYS.stage, stage);
      refreshAppearance(player);
      player.onScreenDisplay.setActionBar(`§d妊娠 P${stage}  ${Math.round(progress * 100)}%`);
      try {
        player.playSound("minepreggo.belly_touch", { volume: 0.4, pitch: 1.4 });
      } catch {}
    } else if (now - num(player, KEYS.lastHud, 0) > 5000) {
      set(player, KEYS.lastHud, now);
      player.onScreenDisplay.setActionBar(`§d妊娠 P${stage}  ${Math.round(progress * 100)}%`);
    }
  }
}

const DIMENSIONS = ["overworld", "nether", "the_end"];

function babiesIn(dimension) {
  try {
    return dimension.getEntities({ type: "minepreggo:zombie_girl_baby" });
  } catch {
    return [];
  }
}

function growBaby(dimension, baby) {
  let location;
  try {
    location = baby.location;
  } catch {
    return false;
  }
  const family = text(baby, KEYS.family, "");
  try {
    const adult = dimension.spawnEntity("minepreggo:zombie_girl", {
      x: location.x,
      y: location.y,
      z: location.z,
    });
    if (adult && family) adult.setDynamicProperty(KEYS.family, family);
    baby.remove();
    return true;
  } catch {
    return false;
  }
}

function isGrown(baby, nowDay, nowTick, nowMs) {
  if (nowDay >= 0 && has(baby, KEYS.bornDay)) {
    return nowDay - num(baby, KEYS.bornDay, 0) >= GROWTH_DAYS;
  }
  if (nowTick >= 0 && has(baby, KEYS.bornTick)) {
    return nowTick - num(baby, KEYS.bornTick, 0) >= GROWTH_DAYS * TICKS_PER_DAY;
  }
  if (has(baby, KEYS.bornAt)) {
    return nowMs - num(baby, KEYS.bornAt, 0) >= GROWTH_REAL_MS;
  }
  return false;
}

export function tickBabies() {
  const nowDay = getWorldDay();
  const nowTick = getWorldTick();
  const nowMs = Date.now();
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch {
      continue;
    }
    for (const baby of babiesIn(dimension)) {
      if (isGrown(baby, nowDay, nowTick, nowMs)) growBaby(dimension, baby);
    }
  }
}

/** Debug: force every loaded baby to adulthood on the next tick. */
export function growAllBabies() {
  const nowDay = getWorldDay();
  const nowTick = getWorldTick();
  const nowMs = Date.now();
  let count = 0;
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch {
      continue;
    }
    for (const baby of babiesIn(dimension)) {
      if (nowDay >= 0) baby.setDynamicProperty(KEYS.bornDay, nowDay - GROWTH_DAYS);
      if (nowTick >= 0) {
        baby.setDynamicProperty(
          KEYS.bornTick,
          Math.max(1, nowTick - GROWTH_DAYS * TICKS_PER_DAY)
        );
      }
      baby.setDynamicProperty(KEYS.bornAt, nowMs - GROWTH_REAL_MS);
      count++;
    }
  }
  tickBabies();
  return count;
}

export function statusText(player) {
  const pregnancy = isPregnant(player)
    ? `P${getPregnancyStage(player)} / ${getPregnancyCount(player)} 胎 / ${getPregnancySpecies(player)}`
    : "无";
  return `性别：${genderName(getGender(player))}\n关系：${getRelation(player)}\n妊娠：${pregnancy}`;
}
