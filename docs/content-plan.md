# Minepreggo × NeedsOfNature 内容计划

> 状态：草案 v0.1（2026-11-07）
> 目标：Minepreggo 提供**性别/妊娠内核**，NeedsOfNature（当前参考 **1.5.3**）提供
> **可交互的性交系统**，在 Bedrock 附加包里合并成一套玩法。
> 关联：[`jar-mod-survey.md`](./jar-mod-survey.md)、[`minepreggo-port.md`](./minepreggo-port.md)。

---

## 0. 一句话

不是“播一段动画”，而是**一个有输入、有回合、有资源、有失败、有后果的互动系统**；
动画只是表现层，妊娠与性别由 Minepreggo 内核统一裁决。
**产子结果使用 NoN 的 `direct` 幼年子代实体，不产出 Minepreggo 的物品胎儿，也不生成蛋。**

### 已确认（2026-11-07）

| 决策 | 结果 |
|---|---|
| 交互模型 | 混合：NoN 的 energy/liquid/peak/escape 概念 + 本工程的输入/UI |
| 输入 | 表单 + 锁定快捷栏道具；原生输入只作可选降级 |
| 产子 | **全部 `direct`**：产程结束直接生成幼年子代，不做蛋 |
| 首版切片 | `zombie_girl` + 玩家 + 妊娠/产子/交互 |
| 子代 | 可成长为伙伴（成年 + 同意 + 关系门槛；幼年排除） |
| 授权 | Minepreggo 未授权；NoN 1.5.3 非商业；**仅私下开发，不发布** |
| NoNpack | ✅ `jar/needsofnature/needs_of_nature_default_packv1.3.0.zip`（1.3.0；覆盖 vanilla + player） |

---

## 1. 设计支柱

1. **单一事实来源**：性别、生育力、妊娠阶段、胎儿/物种只由 `minepreggo` core 维护。
2. **交互优先**：性交是一个 3–5 阶段的互动流程，玩家必须在正确时机输入、管理体力/节奏/伙伴情绪。
3. **伙伴有主体性**：伙伴有欲望、情绪、偏好、边界；不是道具，会拒绝、催促、离场。
4. **后果可追踪**：受孕、关系、体力、液体/脏污、噪音引怪、成就都写回持久状态。
5. **Bedrock 可落地**：所有输入走表单 / 锁定快捷栏道具 / 原生输入三选一，不依赖自定义按键。
6. **一套 UI、一套玩家模型、一套效果表**：禁止 Minepreggo 与 NoN 两套并行。
7. **子代生命周期明确**：幼年不可作为伙伴；成年后需同意/关系；人口有上限。

---

## 2. 系统分层

```
┌─────────────────────────────────────────────────────────┐
│ UI / HUD        请求→同意、场景设置、实时提示、结算       │
├─────────────────────────────────────────────────────────┤
│ Sex Layer       consent → scene → stages → peak → after  │
│ (NoN 设计)      输入判定、体力/兴奋/情绪/噪音、伙伴 AI    │
├─────────────────────────────────────────────────────────┤
│ Animation       自带 stage runner：actor/阶段/速度/停止   │
├─────────────────────────────────────────────────────────┤
│ Pregnancy Core  性别、周期、受孕判定、P0–P9、分娩/流产    │
│ (Minepreggo)    物种/父方/胎儿数、产检、效果             │
├─────────────────────────────────────────────────────────┤
│ Persistence     dynamic properties / entity props / 记分板│
└─────────────────────────────────────────────────────────┘
```

调用方向只有一个：

```
Sex Layer --peak event--> Pregnancy Core.tryConceive(...) --> 妊娠状态
```

Pregnancy Core **不反向依赖** Sex Layer；命令、药水、事件都可以直接调用 `tryConceive`。

---

## 3. 交互性交系统（重点）

### 3.1 为什么不是“只做动画”

| 只做动画 | 本计划 |
|---|---|
| 播放一段固定动画 | 玩家在流程中持续做选择与输入 |
| 结果固定 | 受孕/关系/体力/脏污由过程决定 |
| 伙伴无反应 | 伙伴有欲望、情绪、偏好、拒绝 |
| 失败只是没播完 | 失败/中断/被发现会改变走向 |
| 一次性内容 | 有熟练度、偏好发现、物种差异、可重复 |

### 3.2 场景状态机

```
IDLE
  └─ 发起请求 ──> REQUESTED ──拒绝/超时──> IDLE
                     │ 接受
                     ▼
                  SETUP（伙伴/地点/保护/节奏）
                     │
                     ▼
                  ACTIVE
                  ├─ Stage 1 前戏
                  ├─ Stage 2 进入
                  ├─ Stage 3 节奏
                  ├─ Stage 4 峰值
                  └─ Stage 5 余韵
                     │
          ┌──────────┼──────────┐
          ▼          ▼          ▼
        PEAK      INTERRUPT    FAIL
          │          │          │
          ▼          ▼          ▼
       AFTERCARE <─────── END ──> IDLE
```

- 状态保存在服务端内存 `Map<playerId, Session>`；关键结果写动态属性。
- 断线/重登：会话终止，不回放；妊娠结果已经落盘的不受影响。
- 同一玩家同时只能有一个会话；伙伴同时只能服务一个会话。

### 3.3 核心循环

每个 Stage 是一个 **10–30 秒的输入回合**：

1. 服务端设定目标（例如“保持节奏”“不要太快”“跟上伙伴”）。
2. actionbar 显示：兴奋、伙伴情绪、体力、噪音、当前目标。
3. 玩家输入（见 3.4），服务端判定：
   - 正确/踩点：兴奋 +，伙伴情绪 +，连击 +；
   - 失误/过快/过慢：情绪 −，体力 −，噪音 +；
   - 连续失误：阶段失败。
4. 阶段目标达成 → 进入下一阶段；峰值阶段达成 → `PEAK`。
5. 任何阶段可主动停止（表单/道具），进入 `AFTERCARE` 或直接结束。

**Stage 设计**

| Stage | 时长 | 目标 | 失败后果 |
|---|---|---|---|
| 1 前戏 | 20–40 tick/回合 | 提升伙伴情绪到阈值 | 伙伴拒绝/离开 |
| 2 进入 | 10–20 tick | 选择节奏并稳定 3 次 | 疼痛/情绪下降 |
| 3 节奏 | 持续 | 连击、控制噪音 | 体力耗尽，提前进入余韵 |
| 4 峰值 | 8–20 tick | 在窗口内完成最后一组输入 | 未达成则“差一点”，情绪 − |
| 5 余韵 | 表单 | 选择安抚/交谈/离开 | 影响关系与下次欲望 |

### 3.4 输入方案（Bedrock 现实约束）

Advoreture 的经验：JSON-UI 按钮不能回调脚本；原生按键不可注册；锁定的快捷栏道具最可靠。
因此推荐**混合输入**：

| 方案 | 机制 | 适用 | 备注 |
|---|---|---|---|
| **表单** | `ActionFormData` 每回合 4–6 个按钮 | 请求、场景设置、余韵、结算 | 稳定、跨平台；模态会暂停操作 |
| **锁定快捷栏道具** | 4 个 `minecraft:...` 道具，`itemUse` 回调 | 实时节奏/方向输入 | 已在本仓库 vore 挣扎中验证；需锁槽、不可丢弃 |
| **原生输入** | `player.inputInfo`（跳跃/潜行/移动向量） | 高级模式 | 版本/平台差异，需 try/catch 与降级 |
| **HUD 按钮** | 隐藏表单 + `form_buttons` | 常驻按钮 | 与其它表单互斥，不作为首选 |

**推荐默认**：

- 请求/设置/结算：表单；
- 实时输入：4 个锁定道具（`上/下/左/右` 或 `慢/稳/快/停`），actionbar 提示；
- 设置里提供“原生输入”开关；失败自动降级为道具模式。

道具模式细节：

- 进入 `ACTIVE` 时保存原快捷栏，放入 4 个锁定道具（`ItemLockMode.slot`）；
- 每次输入有 150–250 ms 冷却，防止连点；
- 会话结束按原槽位归还；异常退出用 tick 校验兜底；
- 伙伴也能看到 actionbar 提示（可选）。

### 3.5 资源与数值

| 数值 | 归属 | 范围 | 作用 |
|---|---|---|---|
| 兴奋 `arousal` | 会话 | 0–100 | 推动阶段；峰值需要达到阈值 |
| 伙伴情绪 `mood` | 会话/伙伴 | 0–100 | 过低会拒绝、离场 |
| 体力 `stamina` | 玩家 | 0–100 | 输入消耗；归零强制结束 |
| 能量 `energy` | 玩家（NoN） | 0–100 | 影响欲望、恢复、可选的“再来一次” |
| 液体 `liquid_ml` | 玩家/伙伴（NoN） | 0–容量 | 峰值产出；可装瓶；影响脏污 |
| 脏污 `mess` | 玩家/伙伴（NoN） | 0–100 | 需要清洗；影响 NPC 反应 |
| 噪音 `noise` | 会话 | 0–100 | 过高吸引怪物/村民 |
| 关系 `relation` | 伙伴 | −100–100 | 解锁动作、影响请求成功率 |
| 保护 `protection` | 会话 | 0/1 | 降低受孕率 |

数值全部服务端计算；客户端只读。

### 3.6 伙伴主动性

伙伴不是被动目标：

- **欲望**：`desire` 随时间/上次互动/关系变化；高欲望会主动请求。
- **偏好**：物种/个体不同（节奏、时长、地点、保护、前戏）。
- **情绪**：被忽视、太快、在危险地点会下降；会要求停止。
- **边界**：某些物种/关系阶段拒绝某些动作；同意可随时撤回。
- **记忆**：关系、上次结果、是否受孕、是否被冷落。

AI 请求流程：`desire` 超过阈值 → 附近玩家 → 发请求（聊天/表单）→ 接受/拒绝 → 进入 `SETUP`。
拒绝会小幅降关系；接受成功提升。

### 3.7 风险与后果

- **受孕**：`PEAK` 时调用 `core.tryConceive`；保护、易孕窗、药水、物种、情绪修正概率。
- **体力/能量**：结束后疲劳，短时间降低移动/攻击或禁止再次发起。
- **脏污/液体**：可清洗、装瓶、作为炼药材料（与 Minepreggo 的母乳/标本体系对齐）。
- **噪音**：过高触发附近怪物/村民事件；被发现会中断并降关系。
- **关系**：成功/安抚提升；拒绝/中途停止/被发现降低。
- **成就**：首次、物种、地点、受孕、多人等（与 Minepreggo 的 45 个进度合并）。
- **妊娠**：一旦受孕，后续完全交给 Minepreggo 的 P0–P9/产检/分娩。

### 3.8 失败、中断、逃脱

| 情况 | 结果 |
|---|---|
| 体力归零 | 提前结束，`mood −`，进入疲劳 |
| 伙伴情绪归零 | 伙伴离场，`relation −`，可能拒绝下一次 |
| 玩家主动停止 | 进入余韵；关系按安抚选择变化 |
| 伙伴主动停止 | 立即结束，尊重边界；不惩罚玩家 |
| 噪音/被发现 | 中断，双方短暂负面效果/尴尬 |
| 玩家受击/死亡 | 会话强制结束，清理道具，不结算受孕 |
| 断线 | 会话丢弃；已落盘的妊娠保留 |

### 3.9 多人

- 玩家 A 发起 → 玩家 B 收到表单（接受/拒绝/稍后）。
- 双方都进入 `ACTIVE`；服务端维护同一 `Session`，输入分别计分。
- 第三人只能看到动画/提示（可配置），不能加入。
- 多人受孕只对符合性别与配置的一方判定。
- 跨维度/距离过远直接拒绝。

### 3.10 与 NoN 的对应（已确认：混合）

| NoN 机制 | 本工程做法 |
|---|---|
| attack / escape hits | 保留为“中断/挣脱”路径；v1 是否启用待定 |
| gather（AI 接近、寻路、超时） | 保留为伙伴发起/接近流程 |
| manual peak | 保留为峰值输入（表单/道具） |
| NoN 1.5.3 动画定义（外部 NoNpack） | 换成 `content/sex/*.json` + `stageRunner` |
| energy / liquid | 保留 |
| mess / destroyed skin | 后续 |
| Intiface / 设备联动 | 不做 |
| NoN 客户端相机/输入 mixin | 不做 |

### 3.11 NoNpack 的可用内容与边界（已提供）

默认包：`jar/needsofnature/needs_of_nature_default_packv1.3.0.zip`

| 内容 | 数量 / 示例 | 用途 |
|---|---|---|
| 动画 | 166 个 `.animation.json` | 阶段动画参考 / 转换 |
| 模型 | 43 个 `.geo.json`（player m/f/slim、zombie/creeper/...） | 骨架 / 贴图映射 |
| 动画定义 | 39 个 `afw_animdefs` | `content/sex` schema 来源 |
| 贴图 | 28 张（pregnancy_egg、mess、features） | 产子 / 脏污 |
| 数据 | entity_profiles、liquid_gains、accessory items | 数值 / 物品 |

典型定义：

- `playermplayer`：2 阶段、0.5 s 循环；`playermplayer-cowgirl`：7 阶段、床要求。
- `playerm2player`：3 人；`horsemcollector`：3 actor。
- `player_birth`：3 阶段（4 s / 4 s / 2 s）→ 可作为产程动画。
- `player_defeated-back/belly`：战败 / 攻击结果。
- `player_fill_bottle`：5 s 装瓶。
- actor 标签：`gender.male/female`、`injector V/M`、`receiver`、`activity active/passive`。

**边界**：

- 只覆盖 vanilla 生物 + player；Minepreggo 的 `zombie_girl` / `creeper_girl` /
  `ender_woman` / `slime_girl` 没有对应动画。
- 建议把 girl 实体做成 player/humanoid 骨架（复用 `player.f.geo.json`），
  再复用 `playermplayer` / `playermplayer-cowgirl` 的 player actor 动画；否则需要自制。
- pack 1.3.0 vs mod 1.5.3，需验证兼容性。
- 包内无 LICENSE 文件；按 NoN 1.5.3 notice 的 CC BY-NC-SA 处理。

---

## 4. 妊娠/性别内核（Minepreggo）

### 4.1 性别

- 枚举：`male` / `female` /（可选）`both`。
- 首次进入选择；命令 `/minepreggo:gender` 可改；妊娠中禁止改（可 `force`）。
- 所有系统只读 `core.getGender(entity)`，NoN 层不再维护第二份。

### 4.2 生育力

- 周期、易孕窗、卵子数、精子质量、健康分。
- 来源：Minepreggo 的 fertility/medical checkup；NoN 的 `fertility_increaser` 作为修正。
- `tryConceive` 的输入：`mother/father/species/babies/chance/来源`。

### 4.3 妊娠

- 阶段：`P0–P9` + `labor/prebirth/water_breaking/postbirth`。
- 数据：物种、父方、胎儿数、开始时间、阶段、疼痛/症状、是否龙孕。
- 行为：晨吐、宫缩、 cravings、胎儿移动、产检、医疗台、分娩/流产、哺乳。
- 产出：母乳、标本、成就；**子代按 4.4 的 NoN 模型产出，不再给婴儿物品**。

### 4.4 产子结果（NoN `direct` 模型）

正常分娩**不产出 Minepreggo 的 `baby_*` / `dead_*_fetus` 物品，也不生成蛋**。
产程结束时直接在母亲位置生成 N 个幼年子代实体（对应 NoN `birth_mode=direct`）。

| 项目 | 规则 |
|---|---|
| 数量 | `mp:offspring_count`，受孕时决定，1–16；超出截断 |
| 生成 | 产程最后一段一次性生成；无产程动画时在分娩时生成 |
| 子代初始化 | 幼年、variant/皮肤、自动驯服（可配）、清除对玩家敌意（可配） |
| 位置 | 母亲周围 0.5–2 格随机偏移；医疗台已认领时优先生成在医疗台旁 |
| 失败/流产 | 不生成子代；可选 `dead_*_fetus` 医疗物品（默认关闭） |

**物种 → 子代映射**（全部 `direct`）：

| 物种 | 子代实体 |
|---|---|
| zombie_girl | `minepreggo:zombie_girl`（幼年/variant） |
| creeper_girl | `minepreggo:creeper_girl` |
| ender_woman | `minepreggo:ender_woman` |
| slime_girl | `minepreggo:slime_girl`（小体型） |
| villager | `minecraft:villager`（幼年） |
| human（玩家） | `minepreggo:human_baby`（新增） |
| ender_dragon | `minepreggo:baby_ender_dragon`（新增） |

**子代生命周期**（已确认可成为伙伴）：

- **幼年**：不可作为性交互对象；带 `family` 标签，自动驯服给母亲。
- **成年**：解除幼年限制后进入伙伴池；需要同意、关系门槛、非妊娠/非产程状态。
- **直系亲属**：默认排除（可配置）；待确认。
- **人口上限**：每玩家 32 / 每世界 128（可配）；超限停止生成并提示。
- **成长**：出生后 **30 个游戏日**成年（可配置）；调试命令 `/scriptevent minepreggo:grow` 可强制。
- **继承**：物种、皮肤/variant、性别从父母规则生成；`family` 标签永久保留。

**保留项**：流产/死胎仍可产出 `dead_*_fetus` 医疗物品（可选、默认关闭）；正常分娩不产出任何胎儿物品。

### 4.5 效果

- Minepreggo 的 62 个效果 + NoN 的 6 个（energy/energy_relief/energized/fertility_increaser/filled/pregnant）合并成一张表。
- 同名/同义合并；`pregnant` 只作为状态展示，不参与判定。
- Bedrock 无自定义效果 → 脚本伪效果（标记 + 原版效果 + actionbar/粒子）。

---

## 5. 物种与内容矩阵

首版伙伴（可交互）：

| 物种 | 类型 | 特点 | 受孕 | 产子 | 备注 |
|---|---|---|---|---|---|
| `zombie_girl` | hostile/tamable | 夜间、直接 | ✅ | direct | 首个垂直切片 |
| `creeper_girl` | hostile/tamable | 易紧张、爆炸选项 | ✅ | direct | 需要“安抚”动作 |
| `ender_woman` | hostile/tamable | 怕水、传送 | ✅ | direct | 地点偏好 |
| `slime_girl` | hostile/tamable | 体型/成长 | ✅ | direct | 液体/脏污主题 |
| `villager`（女） | 原版 | 村庄、交易 | ✅ | direct | 关系/名声 |
| `human`（玩家） | 玩家 | 多人/请求 | ✅ | direct | 多人切片 |
| `ender_dragon` | 特殊 | 龙孕 | ✅ | direct | 后期 |

产出的子代按 §4.4 的生命周期处理：幼年排除、成年入池、人口上限、`family` 标签。

NoNpack 只提供 **vanilla 生物 + player** 动画；首版 `zombie_girl` 没有现成动画，
需要用 player/humanoid 骨架映射或自制（见 §3.11）。

每个物种至少需要：

- 欲望/情绪曲线、偏好（节奏/地点/保护）、拒绝台词；
- 3 个阶段动画 + 1 个峰值 + 1 个余韵；
- 受孕基础概率、子代数权重、妊娠期长度；
- 产子方式（`direct`）、子代实体、成长时间、成年后伙伴规则；
- 1 个解锁动作 / 1 个专属物品或效果；
- 图鉴条目（偏好通过互动/产检发现）。

其他 Minepreggo 生物（scientific_illager、reproduction_witch、ill_*）不作为性交伙伴，
保留为服务/敌人/剧情角色。

---

## 6. 物品 / 方块 / 效果

| 类别 | 内容 | 来源 |
|---|---|---|
| 保护 | Diaphragm、Iron Plug、Protector A/V/AV | NoN |
| 生育 | Fertility Increaser、Fertile Nectar、Pregnancy Test | 两者 |
| 能量/液体 | Energy Augmenter/Diminisher/Stabilizer、液体瓶、Horse Liquid Collector | NoN |
| 妊娠 | 孕妇胸甲 P1–P4、Belly Shield P5–P9、护膝、医疗台 | Minepreggo |
| 产子 | 幼年子代实体（`human_baby` / `baby_ender_dragon`）；**不生成蛋** | NoN + 本工程 |
| 标本 | 各类 specimen tube、母乳；胎儿物品仅作流产/医疗遗留（可选） | Minepreggo |
| 食物 | 辣椒/黄瓜/柠檬/巧克力/脑等 | Minepreggo |
| Banner | Minepreggo Official、Naked Belly | Minepreggo |

配方：Minepreggo 122 + NoN 6（自定义配方类型改为工作台/脚本交互）。
方块：4 + Banner；医疗台作为产检/分娩交互点。
效果：合并为一张脚本表（见 4.5）。
正常分娩不产出 `baby_*` / `dead_*_fetus` 物品（见 4.4）。

---

## 7. UI / HUD

| 界面 | 类型 | 说明 |
|---|---|---|
| 首次性别选择 | 表单 | 男/女/（双）；可配置是否可改 |
| 请求/同意 | 表单 | 发起者、对象、关系、保护选项 |
| 场景设置 | 表单 | 伙伴、地点、保护、节奏、开始 |
| 实时 HUD | actionbar + 可选 JSON-UI | 兴奋/情绪/体力/噪音/提示 |
| 结算 | 表单 | 结果、受孕提示（可延迟到验孕）、关系变化 |
| 设置 | 表单 | 成人内容开关、输入模式、难度、伙伴主动性 |
| 医疗/产检 | 表单 | Minepreggo 原有 |
| 图鉴 | 表单 | 物种偏好、已发现动作 |

原则：一个玩家同一时刻只开一个表单；HUD 用 actionbar 优先，JSON-UI 只做常驻条。

---

## 8. 数据模型与同步

### 玩家（dynamic properties）

```
mp:gender            0=male 1=female 2=both
mp:fertility_window  0/1
mp:pregnancy_phase   0..10
mp:species           string
mp:father            string(uuid)
mp:offspring_count   int 1..16
mp:birth_mode        direct（保留字段，未来可扩展 egg）
mp:offspring_entity  string
mp:family            0/1
mp:adult             0/1
mp:energy            0..100
mp:liquid_ml         int
mp:mess              0..100
mp:sex_cooldown      tick
mp:last_partner      uuid
```

### 伙伴（entity properties / dynamic properties）

```
sex:desire       0..100
sex:mood         0..100
sex:relation     -100..100
sex:cooldown     tick
sex:preferences  bitset/string
mp:tamed         0/1
```

### 子代（entity dynamic properties）

```
mp:family         string(uuid)    # 母亲/家庭
mp:adult          0/1             # 成年后进入伙伴池
mp:variant        string(json)    # 皮肤/阶段/性别
mp:owner          string(uuid)    # 自动驯服对象
```

### 会话（内存）

```
Session { stage, tick, arousal, mood, stamina, noise, score, inputs[], protection }
```

### 客户端同步

- 生物：entity properties（`minepreggo:*`）驱动 render controller/animation controller。
- 玩家：当前实现用服务端 `playAnimation`（male/female/chest/belly 四个 controller）同步，
  不依赖 `query.scoreboard`；`mp_state`（display 槽）保留为后续“玩家自有皮肤/预设皮肤”的备选。
- 妊娠阶段/性别/胸部/孕肚/衣物应共用同一套状态，避免多套状态。

---

## 9. 动画与表现

- 自带 `stageRunner`：actor 选择、阶段、速度、停止、排队；服务端驱动，天然同步。
- 玩家：RP `player.entity.json` + `scripts.animate`；`player.playAnimation()` 播放阶段动画。
- 伙伴：Minepreggo 没有实体 geo/animation，只有 `HumanoidModel` + 皮肤；Bedrock 侧用 humanoid geometry + 皮肤重做，新增 `sex_*` 阶段动画。
- NoNpack 可提供 `player.f/m`、vanilla 生物的阶段动画作为转换源；girl 种族需映射到 player 骨架或自制。
- 相机/第一人称：只做温和的视角提示，不移植 NoN 1.5.3 的客户端相机 mixin。
- 音效：Minepreggo 21 + NoN 66 筛选；按阶段触发，音量/字幕可配。
- 粒子：复用 Minepreggo 3 + NoN 6；脏污/液体用贴图或粒子。
- 服装：先不做 destroyed skin；孕妇护甲按阶段换模型/贴图。
- 产程：`labor_*` 阶段 + push 输入；结束时按 4.4 直接生成幼年子代（无蛋）。
- 子代：幼年/成年/变体通过 entity property + render controller；成年后进入伙伴池。

---

## 10. 模块与文件

```
behavior_pack/scripts/minepreggo/
  core/
    state.js          # dynamic property 读写、迁移
    gender.js
    fertility.js
    pregnancy.js
    conceive.js
    birth.js          # 产程、direct 子代生成、成长/家庭标记
    effects.js
    appearance.js
  sex/
    session.js        # 状态机、计时、结算
    consent.js        # 请求/接受/拒绝
    input.js          # 表单/道具/原生输入适配
    director.js       # 动画阶段调度
    partner.js        # 欲望/情绪/关系/AI
    resources.js      # 体力/能量/液体/脏污/噪音
    conceive.js       # peak → core.conceive
  species/
    registry.js       # 物种表、偏好、概率、动画名
    birth.js          # 物种 → 子代实体 / 成长 / 家庭规则
  ui/
    forms.js          # 请求/设置/结算/设置
    hud.js            # actionbar
  data/
    items.js / effects.js / advancements.js
```

资源包：

```
resource_pack/
  entity/player.entity.json          # 唯一玩家定义
  entity/<species>.entity.json
  models/entity/                     # 伙伴 geo + 玩家层
  animations/                        # sex_* 阶段 + 妊娠
  animation_controllers/             # idle/walk/sex 状态
  render_controllers/                # 玩家/伙伴皮肤选择
  textures/                          # 从两个 jar 导入后按需整理
  ui/                                # 一套 HUD/表单皮肤
```

---

## 11. 里程碑

| 里程碑 | 交付 | 验收 |
|---|---|---|
| **M0 骨架** ✅ | 生产线、BP/RP、manifest、校验 | `pipeline.py` 4 个包 0 error |
| **M0.5 内容管线** | NoNpack 解析、`afw_animdefs` → `content/sex` schema、geo/anim 转换、actor 映射 | 能把 `playermplayer` 转成 Bedrock 并播放 |
| **M1 内核** | 性别、生育力、`tryConceive`、P0–P9、**direct 产子**、命令、存档 | 命令受孕 → P0→P9→直接生成幼年子代；重登保持 |
| **M2 交互切片** | 1 物种、请求/同意、3 阶段、道具输入、峰值→受孕 | 完整跑通；失败/中断；双人可选 |
| **M3 系统** | 体力/能量/液体/脏污/噪音、保护、伙伴 AI、4 物种 | 数值可调；关系/欲望生效 |
| **M4 内容** | 全部物种、幼年/成年子代、物品/方块/效果/进度、医疗、图鉴 | 内容表全覆盖；产子无物品胎儿；无重复系统 |
| **M5 打磨** | 动画/音效/UI/多人/平衡/本地化/发布 | 校验 0 error；实机回归通过 |

> **2026-11-07 已落地**：M0、M0.5 的 player 骨架/1 个阶段动画/皮肤、M1 首版、
> M2 的**表单轮次版**（15 秒限时 + 峰值受孕 + direct 产子 + 子代成长）、
> M4 的**玩家外观首版**（male/female 双模型 + 胸部/腹部附加层 + 服务端动画同步）。
> 待做：玩家自有皮肤/护甲/第一人称适配、锁定快捷栏实时输入、其余物种、全量效果/物品、多人双人验证。

---

## 12. 验收标准（摘要）

- 一个玩家从请求到受孕的完整链路可重复 3 次，结果稳定。
- 失败/中断/拒绝/断线都不会留下锁定道具或卡死会话。
- 重登后妊娠阶段、子代数、父方、关系、能量/液体保持一致。
- 产子直接生成 N 个幼年子代，数量与 `mp:offspring_count` 一致；背包不出现 `baby_*`，世界不生成蛋。
- 子代物种、幼年、驯服、variant、`family` 正确；重登后保持。
- 幼年不可进入性交互；成年后满足同意/关系才可成为伙伴；人口上限生效。
- 正常分娩不产出物品胎儿；流产/死胎物品为可选且默认关闭。
- 两个玩家同时交互时，双方 UI 一致，第三人不能加入。
- 玩家/伙伴的性别、妊娠、外观只有一套状态源。
- 无 NoN 妊娠与 Minepreggo 妊娠同时存在的可能。
- 所有 JSON 通过 `validate_build.py`；所有输入在 PC/手机均可操作。

---

## 13. 风险与对策

| 风险 | 影响 | 对策 |
|---|---|---|
| Bedrock 输入受限 | 互动感不足 | 道具+actionbar 为主，原生输入可选 |
| 玩家模型/动画复杂 | 表现力不足 | 先做最小层（性别/胸/孕肚），阶段动画用伙伴+玩家简单动作 |
| 两套系统状态冲突 | 双妊娠/双性别 | core 唯一来源；NoN 只发事件 |
| 62+6 效果 | 维护困难 | 合并表 + 脚本伪效果 + 统一 tick |
| 混淆的 Minepreggo 逻辑 | 细节不准 | 以数据/命令/文案+实机为准，先做可玩近似 |
| 多人同步 | 会话错乱 | 服务端权威；会话超时/断线清理 |
| 子代数量/成长 | 性能、实体爆炸、关系混乱 | 上限 32/128；成年入池需同意/关系；幼年排除 |
| 子代成为伙伴 | 年龄/同意/家庭关系规则 | 成年 + 同意 + 关系门槛；直系亲属默认排除（可配） |
| Bedrock 幼年/驯服组件差异 | 子代不幼年/不驯服 | 物种表 + 组件 fallback；不支持时用 variant/scale |
| 移除物品胎儿 | 旧存档/交易/医疗依赖 | 数据迁移；`dead_*_fetus` 仅保留为可选医疗物品 |
| NoNpack 覆盖/兼容 | girl 种族无现成动画；pack 1.3.0 与 mod 1.5.3 可能不兼容 | girl 用 player 骨架映射；实机验证；必要时找新版 pack |
| 性能 | tick 过载 | 分 tick 调度；会话按需启动 |
| 授权 | 无法发布 | 已确认仅私下开发；Minepreggo ARR 不随包发布；NoN 1.5.3 非商业许可 |
| 内容分级 | 平台限制 | 成人内容开关；发布渠道自选 |

---

## 14. 非目标（首版不做）

- Intiface / buttplug.io 设备联动。
- 运行时生成资源包。
- 自定义 shader / 屏幕后处理。
- 自定义容器 GUI（全部用表单）。
- NoN 1.5.3 的 config 全量移植（远超 1.3.1 的 483 项）。
- NoN 1.5.3 的 430 类动画引擎 / CPM / Figura / 客户端相机；只做自己的 `stageRunner`。
- destroyed skin / 衣物破损与修复（延后）。
- 正常分娩的物品胎儿（`baby_*`）；`dead_*_fetus` 仅作可选医疗遗留。
- v1 的蛋路径（`PregnancyEggEntity`）；全部走 `direct`，蛋作为未来可选项。
- 主机平台导入（仅 PC/手机/Realms）。

---

## 15. 待定决策

| # | 问题 | 结果 / 默认 |
|---|---|---|
| 1 | 交互模型 | ✅ 混合：NoN 系统 + 本工程输入/UI |
| 2 | 输入 | ✅ 表单 + 锁定快捷栏道具 |
| 3 | 首版物种 | ✅ `zombie_girl` 垂直切片 |
| 4 | 产子 | ✅ 全部 `direct`，不生成蛋 |
| 5 | 子代 | ✅ 可成为伙伴（成年 + 同意 + 关系；幼年排除） |
| 6 | 授权 | ✅ Minepreggo 未授权，仅私下开发、不发布 |
| 7 | NoN 子系统 | ⏳ 建议 energy + liquid + peak + escape；mess/skin 后续 |
| 8 | 玩家外观 | ⏳ 性别/胸/孕肚；护甲与衣物后续 |
| 9 | 多人 | ⏳ M2 末尾做双人最小验证 |
| 10 | 伙伴 AI | ⏳ 欲望/请求，不强制 |
| 11 | 内容开关/年龄提示 | ⏳ 首次进入确认 + 设置可关 |
| 12 | NoNpack | ✅ `jar/needsofnature/needs_of_nature_default_packv1.3.0.zip`（覆盖 vanilla + player） |
| 13 | 攻击/挣脱路径 | ⏳ v1 是否包含待定 |
| 14 | 直系亲属规则 | ⏳ 默认排除，可配置 |
| 15 | `human` / 龙子代 | ⏳ 新增简单幼年实体 |
| 16 | 版本目标 | ⏳ 先 1.26.30，或双目标并行 |
