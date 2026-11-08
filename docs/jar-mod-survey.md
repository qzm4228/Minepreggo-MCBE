# `jar/` 模组调研

对 `jar/` 下 6 个文件的静态盘点（2026-11-07）。只做事实记录，不代表已决定移植全部。

| Jar | Mod | Loader / MC | 授权 | 在本工程中的角色 |
|---|---|---|---|---|
| `minepreggo-official-1.3.6-mc1.20.1.jar` | **Minepreggo** 1.3.6（DixMK） | Forge 47 / **1.20.1** | **All Rights Reserved** | 当前移植目标 |
| `needsofnature-1.5.3+1.21.11-fabric.jar` | **NeedsOfNature** 1.5.3（L1Z0） | Fabric / **1.21.11** | **PolyForm-Noncommercial 1.0.0** + 内容 **CC BY-NC-SA 4.0** | 交互/产子模型参考；实际采用版本 |
| `needsofnature-1.3.1.jar` | NeedsOfNature 1.3.1 | Fabric / 1.21.11 | CC0 1.0 | 旧版，仅对照 |
| `animationdirector-1.3.1.jar` | Animation Director 1.3.1（`animationframework`） | Fabric / 1.21.11 | CC0 1.0 | 旧版 1.3.1 的前置；1.5.3 已内置动画引擎 |
| `non-animation-perspective-1.0.1.jar` | NoN Animation Perspective（qbb95） | Fabric / 1.21.11 | MIT | 客户端视角 mod；不移植 |
| `needsofnature-intiface-libs-generated.jar` | NoN Buttplug.io Libraries | Fabric / 客户端库 | EPL-2.0 / Apache-2.0 | 设备依赖库；不移植 |

> **1.5.3 已不再依赖 `animationframework`**：动画引擎被内置到
> `com.nonid.internal.animation`（430 个类，含 CPM / Figura 兼容），
> `animationdirector-1.3.1` 只对 1.3.1 有意义。
> `non-animation-perspective` 是第三方客户端 mod（播放 NoN 动画时隐藏地形），
> `intiface-libs` 是 Buttplug.io 运行时库；两者都不含可移植内容。

---

## 1. Minepreggo 1.3.6

- `modId=minepreggo`，Forge 47 / MC 1.20.1，Java 17，**All Rights Reserved**。
- 2054 个类（另有 `dev/dixmk/lib` 5 个），**类名混淆**；包名可读但绝大多数类直接堆在
  `dev/dixmk/minepreggo/` 根包下。mixins：12 common + 9 client。
- 入口/系统：妊娠状态机、性别与胸部、产检、PreggoMob（可驯服/可骑乘/可交易）、
  科学村民与繁殖女巫、分娩/流产/哺乳、标本与 impregnation、Banner Pattern、医疗台、
  末影龙妊娠、世界结构。

### 内容量

| 类型 | 数量 | 说明 |
|---|---|---|
| 实体 id | 98 | `zombie_girl` / `creeper_girl` / `ender_woman` / `slime_girl` 各有 hostile/tamable + 妊娠 P0–P9 变体；`scientific_illager`、`reproduction_witch`、`ill_*` |
| 物品键 | 501 | 食物、标本管、母乳、胎儿、女性/孕妇胸甲、护膝、Belly Shield P5–P9、Banner Pattern、生成蛋 |
| 状态效果 | 62 | 妊娠 P0–P9、晨吐、宫缩、临产、破水、流产、哺乳、发情、各类 impregnation、full_of_* 等 |
| 方块 | 4 + 2 Banner | `medical_table`、`baby_ender_dragon_block`、`chili_peppers`、`cucumbers` |
| 配方 / 进度 / 掉落表 | 122 / 45 / 13 | 数据可直接转 |
| 世界生成 | 9 biome modifier + 1 结构 | `scientific_illager_hideout`（`.nbt` + jigsaw） |
| 伤害类型 | 5 | `belly_burst`、`menstruation`、`pregnancy_pain`、`pressure`、`raw_food` |
| 资源 | 519 贴图 / 230 模型 / 21 音效 / 3 粒子 / 11 shader | 贴图含 286 实体、113 物品、68 效果图标、49 模型贴图 |
| 语言 | 1188 键 | item 501、entity 98、effect 62、advancements 96、chat 140、book 89、gui 78、command 41 |
| Mixin | 12 + 9 | 玩家/村民/实体/食物/箭/熔炉/袭击/方块；客户端渲染/玩家模型/输入 |

### 移植要点

- 混淆类无法逐类对照；行为要结合 `data/`、`assets/`、语言文案和实机观察逆推。
- **jar 内没有实体 geo/animation**：实体使用 vanilla `HumanoidModel` / `PlayerModel` +
  皮肤贴图；Bedrock 侧要用 humanoid geometry + 皮肤重做，不能直接“复用 Minepreggo 的 geo”。
- Mixin 全部不可移植：`PlayerMixin` / `LivingEntityMixin` / `FoodDataMixin` /
  `PlayerModelMixin` / `GameRendererMixin` 等对应脚本事件、组件和 RP 覆盖。
- 62 个自定义效果、5 个伤害类型 → 脚本伪效果 + 脚本伤害。
- 6 个容器 GUI + 多个交互菜单 → `@minecraft/server-ui` 表单。
- 玩家性别/胸部/孕妇模型 → RP 覆盖 `minecraft:player` + 状态属性（与 Advoreture 的
  `gender_pack` 同一路线）。
- 结构 `.nbt` → `.mcstructure` 或脚本方块放置；9 个 biome modifier → `spawn_rules`。
- 授权为 ARR：**公开分发资产/代码前需作者同意**。

---

## 2. Animation Director 1.3.1（`animationframework`，legacy）

- Fabric，MC 1.21.11，Java 21，依赖 Fabric API + **GeckoLib ≥ 5.4.5**，**CC0 1.0**。
- 描述：*"Mod that allows to play geckolib animations with one or more entities or players"*
  —— 它不是内容模组，而是**动画编排框架**。
- 179 个类，全部可读（`com.afwid`）；包结构：
  `client` 65、`mixin` 27（client 19）、`server` 24、`api` 21、`data` 17、`network` 14、`util` 2。
- 公开 API：`AfwAnimationApi`、`AfwAnimationEvents`（Start/Stop/StageAdvance/AllowStart）、
  `AfwGeckoModelEvents`（Model/Render/BoneItemProp 覆盖）、`AfwDamageBehavior`、`AfwSoundCueEvents`。
- 服务端：`AfwServerAnimationController`；数据：`AfwAnimationDefinitions`；
  网络：Start/Stop/Stage/Speed 的 S2C + Debug C2S；工具：`AfwEntityVariants`、`AfwStageTimeWarp`。
- 能力：多 actor 选择与匹配、分阶段（stage）播放、排队/加入、速度调整、相机控制、
  第一人称处理、伤害行为、方块/水面/空间要求、多人同步、调试指令与快捷键。
- 资源：只有 1 个 `missingmodel.geo.json`、2 张贴图、102 个语言键（71 debug / 21 config / 10 key）。
- **没有**物品/方块/实体/效果注册。

### 移植要点

- 本质是“运行时动画调度器”：Bedrock 可用 `Entity.playAnimation()` + `system.runInterval`
  + 数据表实现选择/阶段/排队/速度；网络同步由服务端驱动，天然跨客户端。
- 相机、鼠标滚轮缩放、第一人称 actor 渲染、19 个客户端 mixin 不可 1:1 还原。
- **1.5.3 已内置动画引擎**（`com.nonid.internal.animation`），不再依赖本 mod；
  这里的 API/字段只对 1.3.1 参考，不作为 1.5.3 的移植依据。

---

## 3. NeedsOfNature 1.5.3（当前版本）

- Fabric，MC 1.21.11，Java 21，依赖 Fabric API + **GeckoLib ≥5.4.5 <6**；
  **不再依赖 `animationframework`**（动画引擎已内置）。
- 授权：代码 **PolyForm-Noncommercial 1.0.0**；美术/音频/模型/动画/文档
  **CC BY-NC-SA 4.0**。**非商业**，付费分发未授权；1.3.1 的 CC0 只适用于旧版。
- 1830 个条目、1436 个类；`com/nonid/internal/animation` 430 类、
  `com/nonid/api/animation` 37 类，另有 client / integration / data / network / pack。
- 内置动画引擎：多 actor、stage、peak、speed、queue、join、相机/第一人称、
  CPM / Figura 兼容、动画包加载顺序与兼容性检查。
- 玩法：能量、液体(ml)、mess、妊娠、性别、攻击/挣脱、gather、manual peak、
  衣物/皮肤破损、Breeding、注射器、后代、统计、Intiface。
- 内容：1366 个 en_us 键；78 音效；78 贴图；35 进度；9 配方；11 粒子；
  9 个 post_effect（give_up_blur）；16+ 物品（含 strapon / spray bottle）+ 5 类药水；
  6 效果；2 实体（`HorseLiquidCollectorEntity`、`PregnancyEggEntity`）；3 个 Trinkets 槽位。
- 产子模型：`birth_mode = egg | direct`，`offspring_min/max` 1–16；
  **本工程采用 `direct`**（已确认），不生成蛋。
- 客户端：自定义 HUD、FOV、Trinkets、皮肤修复、设置页、Intiface、动画包管理。
- 素材外部化：jar 只有 1 个 debug 动画、horse/fish 模型；蛋的默认模型/贴图也不在 jar。
  性交动画/角色模型/贴图与 `afw_animdefs` 都在外部 NoNpack（游戏目录 `needsofnature/`）。
  1.5.3 的“动画包兼容性/加载顺序”界面也证实了这一点。

### 3.1 1.3.1 → 1.5.3 差异

| 项目 | 1.3.1 | 1.5.3 |
|---|---|---|
| 授权 | CC0 | PolyForm-NC + CC BY-NC-SA |
| 动画 | 依赖 AFW | 内置动画引擎 |
| 类数 | 401 | 1436 |
| 语言键 | 681 | 1366 |
| 进度 | 23 | 35 |
| 音效 | 66 | 78 |
| 粒子 | 6 | 11 |
| 配方 | 6 | 9 |
| 新增 | — | 动画包管理/兼容、CPM/Figura、post_effect、喷雾瓶等 |

### 3.2 NoNpack（外部内容包，已提供）

位置：`jar/needsofnature/needs_of_nature_default_packv1.3.0.zip`（0.35 MB，443 条目）。

- `pack.mcmeta`：`animationframework.id = needsofnature:default_pack`，version 1.2.5，
  作者 NoN Team；`pack_format` 64–81。
- **166 个 `.animation.json`、43 个 `.geo.json`、39 个 `afw_animdefs`、28 张实体贴图**。
- 模型：player m/f/slim、cat/cow/creeper/dolphin/fox/horse/pig/rabbit/sheep/
  silverfish/spider/wolf/zombie/enderman 等。
- 动画定义：
  - `playermplayer`、`playermplayer-cowgirl`（7 阶段、床要求）
  - `playerm2player`（3 人）、`horsemcollector`（3 actor）
  - `playerf_manual_peak`、`playerm_manual_peak`、`player_manual_peak-carrot`
  - `player_birth`（3 阶段）、`player_fill_bottle`（5 s）
  - `player_defeated-back/belly`（攻击/战败）
  - `creepermplayer`、`zombiemplayer`、`wolfmplayer` 等 vanilla 生物组合
- 资源：`pregnancy_egg` 默认/蜘蛛/蠹虫贴图、player mess 贴图、动物 features 贴图；
  `non_accessory_items`（diaphragm / iron_plug / protector A/V/AV）、
  `non_entity_profiles`（出生实体/`direct|egg`/子代数量）、`non_liquid_gains`、
  对应配方/进度/Trinkets tags。
- **版本差**：pack 1.3.0 / animationframework 1.2.5，而 mod 是 1.5.3；
  1.5.3 有动画包兼容性检查，实机可能提示差异。先按兼容处理，必要时获取 1.5.3 对应 pack。
- **授权**：包内没有 LICENSE/credits 文件；按 NoN 1.5.3 的 notice，
  动画/模型/美术按 **CC BY-NC-SA 4.0** 处理，第三方素材另算。仅私下/非商业使用。
- **覆盖范围**：**vanilla 生物 + player**，不含 Minepreggo 的
  `zombie_girl` / `creeper_girl` 等自定义种族。girl 需做成 player/humanoid 骨架后
  复用 player-player 动画，或另制动漫。

### 3.3 移植要点

- **NoNpack 已提供**：上面的默认包包含动画/模型/贴图/定义；但只覆盖 vanilla + player。
  Minepreggo 的 girl 种族需要 player 骨架映射或自制动画。
- 不再需要移植 AFW；但 1.5.3 的 430 类动画引擎也不能直接搬到 Bedrock，
  仍需自己的 `stageRunner` + 数据表。
- Mixin / 客户端相机 / 第一人称 / CPM / Figura / Intiface 均不可 1:1 移植。
- 玩家妊娠、性别、液体、能量、皮肤破损 → dynamic properties + 脚本轮询/事件。
- Trinkets → 背包/盔甲槽扫描（与 Advoreture 的 baubles 方案一致）。
- 自定义 HUD → JSON-UI + actionbar/bossbar；设置页 → 表单。
- 运行时生成资源包 → 不适用；资产直接打进 RP。
- 授权非商业：仅私下开发；不得付费分发；发布前遵守 PolyForm / CC BY-NC-SA。

---

## 4. 关系与工程建议

- **NoN 1.5.3** 独立 Fabric 1.21.11，内置动画引擎，**非商业许可**；
  `1.3.1 + animationdirector` 只作为旧版参考。
- **Minepreggo** 独立 Forge 1.20.1，ARR；内容量与 NoN 有主题重叠
  （妊娠/性别/液体/能量），但系统模型不同，不能直接复用代码。
- 当前工程 `config/project.json` 只指向 Minepreggo；`generate.py` 只导入
  `assets/minepreggo`。**其余 jar 不会进入构建**。
- 合并建议：Bedrock 包内只保留 Minepreggo 内核 + NoN 的交互/产子设计；
  资产分别标注授权；**仅私下开发**。
- 推荐顺序：Minepreggo 内核 → 最小 `stageRunner` → 交互 → `direct` 产子；
  NoNpack 缺失时先用占位/自制动画。

---

## 5. 一页对比

| | Minepreggo | NeedsOfNature 1.5.3 | Animation Director 1.3.1（legacy） |
|---|---|---|---|
| 类型 | 内容模组 | 内容模组 + 内置动画引擎 | 框架/库 |
| Loader / MC | Forge / 1.20.1 | Fabric / 1.21.11 | Fabric / 1.21.11 |
| 授权 | ARR | PolyForm-NC + CC BY-NC-SA | CC0 |
| 类数 | 2054（混淆） | 1436（可读） | 179（可读） |
| 注册内容 | 98 实体 / 4 方块 / 501 物品键 / 62 效果 | 16+ 物品 / 6 效果 / 2 实体 / 5 药水 | 无 |
| 核心难点 | 混淆逻辑 + 玩家外观 + 大量 GUI/效果 | 外部 NoNpack + 大量 mixin/设备联动 | 客户端相机/输入/mixin |
| 与当前工程 | **移植目标** | 交互/产子模型参考 | 旧版参考 |
