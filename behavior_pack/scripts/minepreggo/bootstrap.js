/**
 * Minepreggo [Bedrock] — script entry.
 *
 * First vertical slice:
 *   player gender -> interact with zombie girl -> interactive rounds ->
 *   conception -> gestation -> direct birth of baby zombie girls -> growth.
 *
 * Debug commands (/scriptevent):
 *   minepreggo:help
 *   minepreggo:gender female|male
 *   minepreggo:spawn
 *   minepreggo:give
 *   minepreggo:sex
 *   minepreggo:pregnant
 *   minepreggo:stage <0-9>
 *   minepreggo:birth
 *   minepreggo:clear
 *   minepreggo:status
 */
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import {
  KEYS,
  birth,
  clearPregnancy,
  getGender,
  getPregnancyStage,
  giveKit,
  growAllBabies,
  isPregnant,
  setGender,
  setPregnancyProgress,
  showGenderForm,
  showSkinForm,
  startPregnancy,
  statusText,
  tickBabies,
  tickPregnancies,
} from "./state.js";
import { cancelSessionById, findTarget, openIntro, startNearest } from "./sex.js";
import { forgetAppearance, refreshAppearance } from "./appearance.js";

const HELP = [
  "§d[Minepreggo] 调试命令：",
  "/scriptevent minepreggo:gender female|male",
  "/scriptevent minepreggo:skin [default|predefined] —— 皮肤类型",
  "/scriptevent minepreggo:clothing dressed|naked —— 预定义皮肤穿衣/裸体",
  "/scriptevent minepreggo:spawn  —— 在面前生成僵尸娘",
  "/scriptevent minepreggo:give   —— 互动道具 + 生成蛋",
  "/scriptevent minepreggo:sex    —— 与最近僵尸娘开始互动",
  "/scriptevent minepreggo:pregnant —— 直接怀孕（测试）",
  "/scriptevent minepreggo:chest 1.0 —— 设置女性胸部 scale 0.8–1.3",
  "/scriptevent minepreggo:stage 5 —— 把妊娠推进到 P5",
  "/scriptevent minepreggo:birth  —— 强制分娩",
  "/scriptevent minepreggo:grow   —— 强制所有幼体成年",
  "/scriptevent minepreggo:clear  —— 清除妊娠",
  "/scriptevent minepreggo:status —— 查看状态",
  "/scriptevent minepreggo:zombie_stage 5  - 设置最近僵尸娘阶段 0-9",
  "/scriptevent minepreggo:zombie_naked true|false - 穿衣/裸体纹理",
  "/scriptevent minepreggo:zombie_form normal|ill - 普通/病人形态",
  "/scriptevent minepreggo:zombie_expression <0-19|name> - 面部表情覆盖",
  "/scriptevent minepreggo:zombie_reset - 重置阶段/纹理",
].join("\n");

function playerSource(event) {
  const source = event.sourceEntity;
  if (source && source.typeId === "minecraft:player") return source;
  return undefined;
}

// Guard against showing the same selection form twice when the startup check
// and playerSpawn both run around the same time.
const promptingGender = new Set();

function promptGender(player) {
  try {
    if (getGender(player) >= 0 || promptingGender.has(player.id)) return;
    promptingGender.add(player.id);
    Promise.resolve(showGenderForm(player)).finally(() => {
      promptingGender.delete(player.id);
    });
  } catch {
    promptingGender.delete(player.id);
  }
}

function spawnGirl(player) {
  let direction = { x: 0, y: 0, z: 1 };
  try {
    direction = player.getViewDirection();
  } catch {}
  const location = {
    x: player.location.x + direction.x * 3,
    y: player.location.y,
    z: player.location.z + direction.z * 3,
  };
  try {
    const entity = player.dimension.spawnEntity("minepreggo:zombie_girl", location);
    entity?.setDynamicProperty(KEYS.family, player.id);
    if (entity) system.runTimeout(() => applyZombieBody(entity, true), 1);
    player.sendMessage("§d[Minepreggo] 已生成僵尸娘。");
  } catch (error) {
    player.sendMessage(`§c[Minepreggo] 生成失败：${error}`);
  }
}

function nearestZombie(player) {
  try {
    return findTarget(player);
  } catch {
    return undefined;
  }
}

const ZOMBIE_BODY_CONTROLLER = "minepreggo:zombie_body";
const ZOMBIE_ANIM_PREFIX = "animation.minepreggo.zombie_girl.";
const zombiePose = new Map();

function zombieBodyAnimation(target) {
  try {
    const form = Number(target.getProperty("minepreggo:zombie_form") ?? 0);
    const pregnant = Boolean(target.getProperty("minepreggo:zombie_pregnant"));
    const stage = Math.max(
      0,
      Math.min(9, Math.trunc(Number(target.getProperty("minepreggo:zombie_stage") ?? 0)))
    );
    if (form === 1 || !pregnant) return `${ZOMBIE_ANIM_PREFIX}body_base`;
    return `${ZOMBIE_ANIM_PREFIX}body_p${stage}`;
  } catch {
    return `${ZOMBIE_ANIM_PREFIX}body_base`;
  }
}

function playZombieBody(target, animation, force = false) {
  if (!target) return;
  const key = target.id;
  if (!force && zombiePose.get(key) === animation) return;
  zombiePose.set(key, animation);
  try {
    target.playAnimation(animation, {
      players: world.getAllPlayers(),
      blendOutTime: 999999,
      controller: ZOMBIE_BODY_CONTROLLER,
    });
    return;
  } catch {}
  try {
    target.runCommand(
      `playanimation @s ${animation} none 999999 "0" ${ZOMBIE_BODY_CONTROLLER}`
    );
  } catch {
    zombiePose.delete(key);
  }
}

function applyZombieBody(target, force = false) {
  if (!target || target.typeId !== "minepreggo:zombie_girl") return;
  playZombieBody(target, zombieBodyAnimation(target), force);
}

function setZombieProperty(player, key, value, text) {
  const target = nearestZombie(player);
  if (!target) {
    player.sendMessage("§e[Minepreggo] 先靠近并瞄准一个僵尸娘。");
    return false;
  }
  try {
    target.setProperty(key, value);
    applyZombieBody(target, true);
    player.sendMessage(`§d[Minepreggo] ${text}`);
    return true;
  } catch (error) {
    player.sendMessage(`§c[Minepreggo] 设置失败：${error}`);
    return false;
  }
}

function setZombieStage(player, raw) {
  const stage = Number(raw);
  if (!Number.isInteger(stage) || stage < 0 || stage > 9) {
    player.sendMessage("§e用法：/scriptevent minepreggo:zombie_stage <0-9>");
    return;
  }
  const target = nearestZombie(player);
  if (!target) {
    player.sendMessage("§e[Minepreggo] 先靠近并瞄准一个僵尸娘。");
    return;
  }
  try {
    target.setProperty("minepreggo:zombie_pregnant", true);
    target.setProperty("minepreggo:zombie_stage", stage);
    applyZombieBody(target, true);
    player.sendMessage(`§d[Minepreggo] 僵尸娘阶段：P${stage}`);
  } catch (error) {
    player.sendMessage(`§c[Minepreggo] 设置失败：${error}`);
  }
}

function setZombieNaked(player, raw) {
  const target = nearestZombie(player);
  if (!target) {
    player.sendMessage("§e[Minepreggo] 先靠近并瞄准一个僵尸娘。");
    return;
  }
  let naked;
  if (raw === "true" || raw === "1" || raw === "on") naked = true;
  else if (raw === "false" || raw === "0" || raw === "off") naked = false;
  else {
    try {
      naked = !Boolean(target.getProperty("minepreggo:zombie_naked"));
    } catch {
      naked = true;
    }
  }
  setZombieProperty(
    player,
    "minepreggo:zombie_naked",
    naked,
    naked ? "僵尸娘纹理：裸体" : "僵尸娘纹理：穿衣"
  );
}

function setZombieForm(player, raw) {
  if (raw !== "ill" && raw !== "normal") {
    player.sendMessage("§e用法：/scriptevent minepreggo:zombie_form normal|ill");
    return;
  }
  setZombieProperty(
    player,
    "minepreggo:zombie_form",
    raw === "ill" ? 1 : 0,
    raw === "ill" ? "僵尸娘形态：ill" : "僵尸娘形态：normal"
  );
}

const ZOMBIE_EXPRESSIONS = [
  "closed_eyes",
  "face_angry1",
  "face_angry2",
  "face_horny1",
  "face_horny2",
  "face_hostil",
  "face_hostil_pain",
  "face_hostil_surprised",
  "face_pain1",
  "face_pain2",
  "face_pain3",
  "face_pain4",
  "face_post_miscarriage",
  "face_post_partum",
  "face_sad1",
  "face_sad2",
  "face_sad3",
  "face_surprised1",
  "face_surprised2",
];

function setZombieExpression(player, raw) {
  let index = 0;
  if (raw === "0" || raw === "none" || raw === "off" || raw === "") {
    index = 0;
  } else if (/^\d+$/.test(raw)) {
    index = Number(raw);
  } else {
    const found = ZOMBIE_EXPRESSIONS.indexOf(raw);
    if (found < 0) {
      player.sendMessage(
        "§e用法：/scriptevent minepreggo:zombie_expression <0-19|name>"
      );
      return;
    }
    index = found + 1;
  }
  if (!Number.isInteger(index) || index < 0 || index > ZOMBIE_EXPRESSIONS.length) {
    player.sendMessage(
      "§e用法：/scriptevent minepreggo:zombie_expression <0-19|name>"
    );
    return;
  }
  setZombieProperty(
    player,
    "minepreggo:zombie_expression",
    index,
    index === 0
      ? "僵尸娘表情：无"
      : `僵尸娘表情：${ZOMBIE_EXPRESSIONS[index - 1]}`
  );
}

function resetZombie(player) {
  const target = nearestZombie(player);
  if (!target) {
    player.sendMessage("§e[Minepreggo] 先靠近并瞄准一个僵尸娘。");
    return;
  }
  try {
    target.setProperty("minepreggo:zombie_pregnant", false);
    target.setProperty("minepreggo:zombie_stage", 0);
    target.setProperty("minepreggo:zombie_naked", false);
    target.setProperty("minepreggo:zombie_form", 0);
    target.setProperty("minepreggo:zombie_expression", 0);
    applyZombieBody(target, true);
    player.sendMessage("§d[Minepreggo] 僵尸娘外观已重置（基础形态）。");
  } catch (error) {
    player.sendMessage(`§c[Minepreggo] 重置失败：${error}`);
  }
}

world.afterEvents.playerSpawn.subscribe((event) => {
  const player = event.player;
  cancelSessionById(player.id);
  system.runTimeout(() => {
    try {
      refreshAppearance(player, true);
    } catch {}
  }, 1);
  system.runTimeout(() => {
    try {
      // Also replay every online player's pose. A newly joined client does not
      // inherit animation packets that were sent before it connected.
      for (const online of world.getPlayers()) refreshAppearance(online, true);
    } catch {}
  }, 20);
  system.runTimeout(() => {
    try {
      if (getGender(player) < 0) promptGender(player);
      else if (event.initialSpawn) giveKit(player);
    } catch {}
  }, 40);
});

try {
  world.afterEvents.playerLeave.subscribe((event) => {
    cancelSessionById(event.playerId);
    forgetAppearance(event.playerId);
    promptingGender.delete(event.playerId);
  });
} catch {}

try {
  // A dimension change recreates the client-side player render state; the
  // playAnimation poses must be replayed after the destination chunk loads.
  world.afterEvents.playerDimensionChange.subscribe((event) => {
    const player = event.player;
    system.runTimeout(() => {
      try {
        refreshAppearance(player, true);
      } catch {}
    }, 20);
  });
} catch {}

world.afterEvents.entityDie.subscribe((event) => {
  try {
    if (event.deadEntity?.typeId === "minecraft:player") clearPregnancy(event.deadEntity);
  } catch {}
});

world.afterEvents.itemUse.subscribe((event) => {
  try {
    const player = event.source;
    if (!player || player.typeId !== "minecraft:player") return;
    if (event.itemStack?.typeId === "minepreggo:interaction_wand") {
      openIntro(player);
    }
  } catch {}
});

// Some Bedrock versions consume the right-click as an entity interaction
// instead of itemUse; this is the fallback for that path.
try {
  world.afterEvents.entityInteract.subscribe((event) => {
    try {
      const player = event.source;
      const target = event.entity;
      if (player?.typeId !== "minecraft:player") return;
      if (target?.typeId !== "minepreggo:zombie_girl") return;
      const item = event.itemStack;
      if (!item || item.typeId === "minepreggo:interaction_wand") openIntro(player);
    } catch {}
  });
} catch {}

// Covers /reload and hot-installing the pack while players are already online.
system.runTimeout(() => {
  try {
    for (const player of world.getPlayers()) {
      refreshAppearance(player, true);
      if (getGender(player) < 0) promptGender(player);
    }
  } catch {}
}, 40);

// Players can stay on the loading screen for a long time, and the client drops
// forms requested before it is ready. Keep checking until the player actually
// picks a gender; promptGender() guards against stacking several forms.
system.runInterval(() => {
  try {
    for (const player of world.getPlayers()) {
      if (getGender(player) < 0) promptGender(player);
    }
  } catch {}
}, 40);

system.afterEvents.scriptEventReceive.subscribe((event) => {
  try {
    const player = playerSource(event);
    const id = String(event.id ?? "").toLowerCase();
    if (id === "minepreggo:help") {
      if (player) player.sendMessage(HELP);
      else world.sendMessage(HELP);
      return;
    }
    if (!player) {
      world.sendMessage("§c[Minepreggo] 该命令需要玩家执行。");
      return;
    }

    const message = String(event.message ?? "").trim().toLowerCase();
    switch (id) {
      case "minepreggo:gender":
        if (message === "male" || message === "m" || message === "男") setGender(player, 0);
        else if (message === "female" || message === "f" || message === "女") setGender(player, 1);
        else {
          showGenderForm(player);
          return;
        }
        player.sendMessage(`§d[Minepreggo] 性别：${getGender(player) === 1 ? "女性" : "男性"}`);
        break;
      case "minepreggo:skin": {
        const values = { default: 0, predefined: 1, "0": 0, "1": 1 };
        if (message in values) {
          player.setDynamicProperty("minepreggo:skin", values[message]);
          refreshAppearance(player, true);
          player.sendMessage(`§d[Minepreggo] 皮肤：${["默认（玩家皮肤）", "预设（女性 Alex / 男性 Steve）"][values[message]]}`);
        } else {
          showSkinForm(player);
        }
        break;
      }
      case "minepreggo:spawn":
        spawnGirl(player);
        break;
      case "minepreggo:give":
        giveKit(player);
        break;
      case "minepreggo:sex":
        startNearest(player);
        break;
      case "minepreggo:pregnant":
        startPregnancy(player, "zombie_girl", 2);
        break;
      case "minepreggo:chest": {
        const chest = Number(message);
        if (!Number.isFinite(chest)) {
          player.sendMessage("§e用法：/scriptevent minepreggo:chest <0.8-1.3>");
        } else {
          const value = Math.max(0.8, Math.min(1.3, Math.round(chest * 20) / 20));
          player.setDynamicProperty("minepreggo:chest", value);
          refreshAppearance(player, true);
          player.sendMessage(`§d[Minepreggo] 胸部 scale：${value.toFixed(2)}`);
        }
        break;
      }
      case "minepreggo:clothing":
        if (message === "dressed" || message === "naked") {
          player.setDynamicProperty("minepreggo:clothing", message === "naked" ? 1 : 0);
          refreshAppearance(player, true);
          player.sendMessage(`§d[Minepreggo] 预定义皮肤：${message}`);
        } else {
          player.sendMessage("§e用法：/scriptevent minepreggo:clothing dressed|naked");
        }
        break;
      case "minepreggo:stage": {
        const stage = Number(message);
        if (!Number.isFinite(stage)) {
          player.sendMessage("§e用法：/scriptevent minepreggo:stage <0-9>");
        } else if (!setPregnancyProgress(player, stage)) {
          player.sendMessage("§e当前没有妊娠。");
        } else {
          player.sendMessage(`§d[Minepreggo] 妊娠推进到 P${getPregnancyStage(player)}。`);
        }
        break;
      }
      case "minepreggo:birth":
        if (isPregnant(player)) birth(player);
        else player.sendMessage("§e当前没有妊娠。");
        break;
      case "minepreggo:grow": {
        const count = growAllBabies();
        player.sendMessage(`§d[Minepreggo] 强制成长 ${count} 个幼体。`);
        break;
      }
      case "minepreggo:clear":
        clearPregnancy(player);
        player.sendMessage("§d[Minepreggo] 已清除妊娠。");
        break;
      case "minepreggo:status":
        new ActionFormData()
          .title("Minepreggo · 状态")
          .body(statusText(player))
          .button("关闭")
          .show(player)
          .catch(() => {});
        break;
      case "minepreggo:zombie_stage":
        setZombieStage(player, message);
        break;
      case "minepreggo:zombie_naked":
        setZombieNaked(player, message);
        break;
      case "minepreggo:zombie_form":
        setZombieForm(player, message);
        break;
      case "minepreggo:zombie_expression":
        setZombieExpression(player, message);
        break;
      case "minepreggo:zombie_reset":
        resetZombie(player);
        break;
      default:
        player.sendMessage(HELP);
        break;
    }
  } catch (error) {
    console.warn(`[minepreggo] command error: ${error}`);
  }
});

try {
  world.afterEvents.entitySpawn.subscribe((event) => {
    const entity = event.entity;
    if (entity?.typeId === "minepreggo:zombie_girl") {
      system.runTimeout(() => applyZombieBody(entity, true), 1);
    }
  });
} catch {}

try {
  world.afterEvents.entityLoad.subscribe((event) => {
    const entity = event.entity;
    if (entity?.typeId === "minepreggo:zombie_girl") {
      system.runTimeout(() => applyZombieBody(entity, true), 1);
    }
  });
} catch {}

function scanZombieBodies(force = false) {
  try {
    for (const player of world.getPlayers()) {
      for (const entity of player.dimension.getEntities({
        type: "minepreggo:zombie_girl",
      })) {
        applyZombieBody(entity, force);
      }
    }
  } catch {}
}

system.runTimeout(() => scanZombieBodies(true), 1);
system.runInterval(() => scanZombieBodies(), 20);
// Low-frequency re-assert like gender_pack's POSE_REFRESH; this recovers the
// pose if a client reloads the entity/chunk and drops the animation channel.
system.runInterval(() => scanZombieBodies(true), 200);

system.runInterval(() => {
  try {
    tickPregnancies();
  } catch (error) {
    console.warn(`[minepreggo] pregnancy tick: ${error}`);
  }
}, 20);

system.runInterval(() => {
  try {
    tickBabies();
  } catch (error) {
    console.warn(`[minepreggo] baby tick: ${error}`);
  }
}, 100);

// Re-assert gender/chest/belly poses every 2 ticks. The user explicitly wants
// the model state re-sent at this rate; raise this constant if a low-end device
// shows animation/command stutter.
const APPEARANCE_RESEND_TICKS = 2;
system.runInterval(() => {
  try {
    for (const player of world.getPlayers()) refreshAppearance(player, true);
  } catch {}
}, APPEARANCE_RESEND_TICKS);

console.info("[minepreggo] first slice loaded");
