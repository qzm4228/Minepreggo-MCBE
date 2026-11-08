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
import { cancelSessionById, openIntro, startNearest } from "./sex.js";
import { forgetAppearance, refreshAppearance } from "./appearance.js";

const HELP = [
  "§d[Minepreggo] 调试命令：",
  "/scriptevent minepreggo:gender female|male",
  "/scriptevent minepreggo:skin [default|predefined] —— 皮肤类型",
  "/scriptevent minepreggo:spawn  —— 在面前生成僵尸娘",
  "/scriptevent minepreggo:give   —— 互动道具 + 生成蛋",
  "/scriptevent minepreggo:sex    —— 与最近僵尸娘开始互动",
  "/scriptevent minepreggo:pregnant —— 直接怀孕（测试）",
  "/scriptevent minepreggo:chest 3 —— 设置女性胸部尺寸 0–5",
  "/scriptevent minepreggo:stage 5 —— 把妊娠推进到 P5",
  "/scriptevent minepreggo:birth  —— 强制分娩",
  "/scriptevent minepreggo:grow   —— 强制所有幼体成年",
  "/scriptevent minepreggo:clear  —— 清除妊娠",
  "/scriptevent minepreggo:status —— 查看状态",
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
    player.sendMessage("§d[Minepreggo] 已生成僵尸娘。");
  } catch (error) {
    player.sendMessage(`§c[Minepreggo] 生成失败：${error}`);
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
          player.sendMessage("§e用法：/scriptevent minepreggo:chest <0-5>");
        } else {
          const value = Math.max(0, Math.min(5, Math.trunc(chest)));
          player.setDynamicProperty("minepreggo:chest", value);
          refreshAppearance(player, true);
          player.sendMessage(`§d[Minepreggo] 胸部尺寸：${value}`);
        }
        break;
      }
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
      default:
        player.sendMessage(HELP);
        break;
    }
  } catch (error) {
    console.warn(`[minepreggo] command error: ${error}`);
  }
});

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
