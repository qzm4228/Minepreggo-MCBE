/**
 * Minepreggo [Bedrock] — first interactive line.
 *
 * The scene is a form-driven interaction loop: each round shows the partner's
 * prompt, the player picks an action, and arousal / mood / stamina move. It is
 * deliberately server-authoritative and reload-safe (sessions are memory-only;
 * the resulting pregnancy is persisted).
 */
import { system, world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import {
  KEYS,
  getGender,
  genderName,
  getRelation,
  setRelation,
  statusText,
  tryConceive,
} from "./state.js";

const ACTIONS = ["慢一点", "保持节奏", "快一点"];
const STAGES = [
  { name: "前戏", rounds: 2 },
  { name: "节奏", rounds: 2 },
  { name: "深入", rounds: 2 },
  { name: "峰值", rounds: 2 },
];

const sessions = new Map();
const lastIntroAt = new Map();

function distance(a, b) {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  const dz = a.z - b.z;
  return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

function randomPrompt() {
  return ACTIONS[Math.floor(Math.random() * ACTIONS.length)];
}

function getTarget(player, session) {
  try {
    const found = world.getEntity(session.targetId);
    if (found) return found;
  } catch {}
  return session.target;
}

export function findTarget(player) {
  try {
    const hits = player.getEntitiesFromViewDirection({ maxDistance: 8 });
    for (const hit of hits) {
      const entity = hit.entity;
      if (entity && entity.typeId === "minepreggo:zombie_girl") return entity;
    }
  } catch {}

  try {
    const entities = player.dimension.getEntities({
      location: player.location,
      maxDistance: 8,
      type: "minepreggo:zombie_girl",
    });
    let best;
    let bestDistance = Infinity;
    for (const entity of entities) {
      const d = distance(player.location, entity.location);
      if (d < bestDistance) {
        best = entity;
        bestDistance = d;
      }
    }
    return best;
  } catch {
    return undefined;
  }
}

function play(target, name) {
  try {
    target.playAnimation(name);
    return true;
  } catch {
    return false;
  }
}

function setSexProperty(target, active) {
  try {
    target.setProperty("minepreggo:sex", active);
  } catch {}
}

function stopAnimation(target) {
  if (!target) return;
  setSexProperty(target, false);
  if (!play(target, "animation.minepreggo.zombie_girl.idle")) {
    play(target, "idle");
  }
}

function cooldownLeft(player) {
  try {
    const until = Number(player.getDynamicProperty(KEYS.cooldown) ?? 0);
    return Math.max(0, until - Date.now());
  } catch {
    return 0;
  }
}

export function openIntro(player) {
  const now = Date.now();
  if (now - (lastIntroAt.get(player.id) ?? 0) < 500) return;
  lastIntroAt.set(player.id, now);

  const target = findTarget(player);
  if (!target) {
    player.sendMessage("§e[Minepreggo] 先靠近并瞄准一个僵尸娘。");
    return;
  }
  const left = cooldownLeft(player);
  if (left > 0) {
    player.sendMessage(`§e[Minepreggo] 还需等待 ${Math.ceil(left / 1000)} 秒。`);
    return;
  }

  new ActionFormData()
    .title("Minepreggo · 僵尸娘")
    .body(
      `目标：僵尸娘\n你的性别：${genderName(getGender(player))}\n关系：${getRelation(player)}\n\n` +
        "互动是一轮一轮的选择：每轮会提示一个动作，选对会提升兴奋与情绪。"
    )
    .button("开始互动")
    .button("查看状态")
    .button("取消")
    .show(player)
    .then((result) => {
      if (result.canceled) return;
      system.runTimeout(() => {
        if (result.selection === 0) startSession(player, target);
        else if (result.selection === 1) showStatus(player, target);
      }, 1);
    })
    .catch(() => {});
}

function showStatus(player, target) {
  new ActionFormData()
    .title("Minepreggo · 状态")
    .body(`${statusText(player)}\n\n目标：${target.typeId}`)
    .button("返回")
    .show(player)
    .then((result) => {
      if (!result.canceled && result.selection === 0) {
        system.runTimeout(() => openIntro(player), 1);
      }
    })
    .catch(() => {});
}

export function cancelSessionById(playerId) {
  sessions.delete(playerId);
}

export function startNearest(player) {
  const target = findTarget(player);
  if (!target) {
    player.sendMessage("§e[Minepreggo] 8 格内没有僵尸娘。");
    return;
  }
  startSession(player, target);
}

function startSession(player, target) {
  if (sessions.has(player.id)) {
    player.sendMessage("§e[Minepreggo] 已有进行中的互动。");
    return;
  }
  if (!target || target.typeId !== "minepreggo:zombie_girl") return;
  for (const session of sessions.values()) {
    if (session.targetId === target.id) {
      player.sendMessage("§e[Minepreggo] 她正在和别的玩家互动。");
      return;
    }
  }
  try {
    if (distance(player.location, target.location) > 10) {
      player.sendMessage("§e[Minepreggo] 距离太远了。");
      return;
    }
  } catch {
    return;
  }

  sessions.set(player.id, {
    targetId: target.id,
    target,
    stage: 0,
    round: 0,
    arousal: 0,
    mood: 70,
    stamina: 100,
    score: 0,
    prompt: randomPrompt(),
  });

  setSexProperty(target, true);
  if (!play(target, "animation.minepreggo.zombie_girl.sex_p1")) {
    play(target, "sex_p1");
  }
  try {
    player.playSound("minepreggo.belly_touch", { volume: 0.7, pitch: 1.2 });
  } catch {}
  player.onScreenDisplay.setActionBar("§d互动开始");
  system.runTimeout(() => runRound(player), 1);
}

function runRound(player) {
  const session = sessions.get(player.id);
  if (!session) return;

  const target = getTarget(player, session);
  if (!target) {
    endSession(player, "目标不在了");
    return;
  }
  try {
    if (distance(player.location, target.location) > 12) {
      endSession(player, "距离太远");
      return;
    }
  } catch {
    endSession(player, "目标不在了");
    return;
  }

  const stage = STAGES[session.stage];
  session.prompt = randomPrompt();
  session.roundStartedAt = Date.now();
  const body =
    `阶段 ${session.stage + 1}/${STAGES.length} · ${stage.name}\n` +
    `兴奋 ${session.arousal}/100   情绪 ${session.mood}/100   体力 ${session.stamina}/100\n` +
    `连击 ${session.score}\n\n` +
    `提示：这次要「${session.prompt}」\n` +
    "（15 秒内作答，太慢会被视为失误）";

  new ActionFormData()
    .title("Minepreggo · 互动")
    .body(body)
    .button("慢一点")
    .button("保持节奏")
    .button("快一点")
    .button("停下")
    .show(player)
    .then((result) => {
      if (result.canceled || result.selection === 3) {
        endSession(player, "你停下了");
        return;
      }
      const timedOut = Date.now() - (session.roundStartedAt ?? Date.now()) > 15000;
      const action = timedOut ? "__timeout__" : ACTIONS[result.selection] ?? ACTIONS[1];
      if (timedOut) player.sendMessage("§7太慢了……");
      system.runTimeout(() => applyAction(player, session, target, action), 1);
    })
    .catch(() => endSession(player, "界面被占用"));
}

function applyAction(player, session, target, action) {
  const correct = action === session.prompt;
  if (correct) {
    session.score++;
    session.arousal = Math.min(120, session.arousal + 12 + Math.min(10, session.score * 2));
    session.mood = Math.min(100, session.mood + 6);
    session.stamina = Math.max(0, session.stamina - 4);
    try {
      player.playSound("minepreggo.belly_touch", {
        volume: 0.5,
        pitch: 1.2 + session.score * 0.03,
      });
    } catch {}
  } else {
    session.score = 0;
    session.arousal = Math.max(0, session.arousal - 4);
    session.mood = Math.max(0, session.mood - 14);
    session.stamina = Math.max(0, session.stamina - 10);
    try {
      player.playSound("minepreggo.pregnancy_pain1", { volume: 0.4, pitch: 1.4 });
    } catch {}
  }

  session.round++;
  player.onScreenDisplay.setActionBar(
    `§d兴奋 ${session.arousal}/100  情绪 ${session.mood}/100  体力 ${session.stamina}/100`
  );

  if (session.mood <= 0) {
    endSession(player, "她的情绪跌到谷底，转身离开了。");
    return;
  }
  if (session.stamina <= 0) {
    endSession(player, "你太累了，互动结束。");
    return;
  }

  if (session.stage < STAGES.length - 1) {
    if (session.round >= STAGES[session.stage].rounds) {
      session.stage++;
      session.round = 0;
      session.arousal = Math.min(100, session.arousal + 5);
      player.sendMessage(`§d进入阶段：${STAGES[session.stage].name}`);
    }
  } else if (session.round >= STAGES[session.stage].rounds || session.arousal >= 100) {
    system.runTimeout(() => peak(player, session, target), 1);
    return;
  }

  system.runTimeout(() => runRound(player), 1);
}

function peak(player, session, target) {
  if (!play(target, "animation.minepreggo.zombie_girl.sex_peak")) {
    play(target, "sex_peak");
  }

  const conceived = tryConceive(player, target, "zombie_girl");
  if (conceived) {
    player.sendMessage("§d[受孕] 你感到体内一阵温热……");
  } else if (getGender(player) !== 1) {
    player.sendMessage(
      `§7[结果] 当前性别（${genderName(getGender(player))}）不会怀孕；关系提升了。`
    );
  } else {
    player.sendMessage("§7[结果] 这次没有怀上。");
  }
  setRelation(player, getRelation(player) + 5);
  player.onScreenDisplay.setActionBar("§d峰值");

  new ActionFormData()
    .title("Minepreggo · 余韵")
    .body(`互动结束。\n关系：${getRelation(player)}`)
    .button("安抚她")
    .button("离开")
    .show(player)
    .then((result) => {
      if (!result.canceled && result.selection === 0) {
        setRelation(player, getRelation(player) + 3);
        player.sendMessage("§d你安抚了她，关系 +3。");
      }
      endSession(player, "互动结束");
    })
    .catch(() => endSession(player, "互动结束"));
}

function endSession(player, message) {
  const session = sessions.get(player.id);
  sessions.delete(player.id);
  try {
    player.setDynamicProperty(KEYS.cooldown, Date.now() + 60000);
  } catch {}
  if (session) {
    const target = getTarget(player, session);
    stopAnimation(target);
  }
  player.onScreenDisplay.setActionBar("§7互动结束");
  if (message) player.sendMessage(`§7[Minepreggo] ${message}`);
}
