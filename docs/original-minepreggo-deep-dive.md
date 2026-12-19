# Minepreggo 1.3.6 原始模组深度笔记

> 目的：在继续移植前，把 Java 原版的实际状态机、数值、界面、实体族和 NoN 交叉边界记录清楚。
>
> 来源：反编译树 `.work/mp_src`（1054 个 Java 文件：1011 根包 + 21 mixin + 7 event + 5 client event + 4 capability + 4 loot + 1 JEI + 1 server event）和 `.work/non_src`（201 个 Java 文件）。不把反编译代码当作用户文案，也不把这里的类名当成 Bedrock 公开 API。
>
> 重要：`docs/java-mod-reference.md` 是早期 PCraftRevorn 笔记，不是本文档；Minepreggo 的内部细节以本文档为准。

---

## 1. 入口、注册表和能力

### 1.1 入口

- 主类：`MinepreggoLoadingContext`，`@Mod("minepreggo")`。
- Forge 47 / MC 1.20.1 / Java 17。
- 配置：`fW` 持有两份 `ForgeConfigSpec`：
  - `fW.xG` = client 配置（`fT`）
  - `fW.xH` = server 配置（`fZ`：`fX` Misc、`fV` Fertility、`fY` Pregnancy）
- 注册总线：每个 `g*_0` 注册类把自己的 `DeferredRegister` 注册到 mod event bus。
- 通用事件：`MinecraftForge.EVENT_BUS.register(this)`；`MinepreggoLoadingContext` 还注册了 capability、属性、生成点、client、配置重载等监听器。

### 1.2 注册表类

| 类 | 注册内容 | 备注 |
|---|---|---|
| `gh_0` | `EntityType` | 98 个生物 + 4 个非生物/投射物/腹部部件；共 102 个 id |
| `gj_0` | `Item` | 215 个显式注册，其中 93 个是生成蛋 |
| `gd_0` | `Block` | 4 个：`medical_table`、`chili_peppers`、`cucumbers`、`baby_ender_dragon_block` |
| `gc_0` | `BlockEntityType` | `medical_table` |
| `gn_0` | `MobEffect` | 62 个 |
| `gm_0` | `MenuType` | 149 个（PreggoMob P0–P9 主菜单/背包 + 玩家设置等） |
| `gq_0` | `Potion` | 70 个（`impregnation_*`、`zombie_impregnation_*` 等） |
| `go_0` | `ParticleType` | 3 个：`nausea`、`blood_drip_land`、`blood_drip_fall` |
| `gu_0` | `SoundEvent` | 21 个 |
| `gb_0` | Banner Pattern | `minepreggo_official`、`naked_belly` |
| `gx_0` | Villager Profession | 繁殖/医生相关 |
| `gl_0` | `Registries.f_257023_` | 需要继续确认（反编译常量名不可读） |
| `gw_0` | `Registries.f_279569_` | 需要继续确认 |
| `gk_0` | Loot modifier serializer | 4 个 loot modifier |
| `gr_0` / `gs_0` | Recipe type / serializer | 122 个配方 |
| `gt_0` | `Registries.f_256937_` | 需要继续确认 |

### 1.3 Capability

`ge_0` 中四个能力，`MinepreggoLoadingContext.registerCapabilities` 注册：

| 能力字段 | 实现 | 载体 |
|---|---|---|
| `ge_0.zo` | `kR` | 玩家 |
| `ge_0.zp` | `nK` | 村民 |
| `ge_0.zq` | `bH` | 末影力量 |
| `ge_0.zr` | `rd_0` | 衣物/服装数据 |

Provider 类在 `capability/` 下：`PlayerDataProvider`、`VillagerDataProvider`、`EnderPowerDataProvider`、`ClothingDataProvider`。

### 1.4 网络

- `gQ` 是 `SimpleChannel`，`gQ.MY` 是通道实例。
- 客户端/服务端同步包很多，关键包：
  - `hu_0`：玩家初始设置（gender、skin、`lh_0`）
  - `hF`：是否显示主菜单
  - `ia_0`：gender + skin 同步
  - `ic_0`：同步设置（body state / boob scale / render body）
  - `hO`：清空妊娠
  - `hV`：妊娠生命周期
  - `ib_0`：泌乳
  - `ie_0` / `id_0` / `hS` / `ig_0` / `hR`：妊娠阶段、疼痛、症状、出生、进度
  - `ih_0` / `if_0`：妊娠阶段/计时提示
- 结论：原版的“服务端裁决 + 客户端展示”非常重；Bedrock 移植必须把状态放服务端，客户端只做表现。

---

## 2. 玩家状态模型

### 2.1 `kR`：玩家总数据

`kR implements kL`，NBT 键：

```text
DataSkinType          lg_0（DEFAULT / PREDEFINED）
DataShowMainMenu      boolean
GenderType            nW（UNKNOWN / MALE / FEMALE）
PlayerStatistic       ld_0（统计）
PlayerAnimationState  kQ（动画状态）
FemalePlayerImpl      kH（女性数据，仅女性）
MalePlayerImpl        kO（男性数据，仅男性）
PlayeSyncedSetting    lh_0（同步设置）
```

行为：

- `b(nW)` 切换性别时先 `oe()` 失效旧的女性/男性 LazyOptional，再按性别创建新的 `kH`/`kO`。
- `na()` 重置为 `UNKNOWN`、DEFAULT skin、显示主菜单、清空动画状态、清空同步设置。
- `T/U/V/W` 分别同步 gender+skin、同步设置、完整状态、菜单标志。
- 旧存档 `DataSkinType = "CUSTOM"` 会映射为 `DEFAULT`。

### 2.2 性别和皮肤枚举

```text
nW: UNKNOWN, MALE, FEMALE
lg_0: DEFAULT, PREDEFINED
```

- `DEFAULT`：玩家自己的皮肤。
- `PREDEFINED`：女性 Alex / 男性 Steve。
- 没有“独立 Steve/Alex 三选一”。
- 原版 `eu_0` 还有一个按用户名映射的 predefined skin 表；没有命中时女性默认 Alex、男性默认 Steve。

### 2.3 `lh_0`：同步设置

字段：

```text
BodyState          lj_0（DRESSED / NAKED）
BoobsScale         kF（浮点 0.8–1.3）
RenderFemaleBody   boolean
```

- `kF` 把 0.8–1.3 的 scale 映射到 `kG` 的 SMALL / MEDIUM / LARGE：
  - SMALL: scale 0.9, yOffset 0.6, separation 0.25
  - MEDIUM: scale 1.0, yOffset 0.0, separation 0.1
  - LARGE: scale 1.2, yOffset -0.8, separation 0.0
- `kG.t/u` 在三个锚点之间线性插值，得到实际 yOffset/separation。
- 出生时会把 body state 设为 `NAKED`，产后结束再设回 `DRESSED`；衣物/护甲会被移除或限制。
- 原版有“是否渲染女性身体”开关；关闭后仍保留性别/妊娠逻辑，只是不画身体层。

**这比当前 Bedrock 的 `minepreggo:chest 0..5` 更细。** 当前实现是整数 0–5；原版是 0.8–1.3 的连续 scale。

### 2.4 玩家设置菜单 `ab_0`

原版主菜单是客户端 `AbstractContainerScreen`：

- 第一页：
  - 性别：女性（默认选中）/ 男性
  - 皮肤：默认皮肤（默认选中）/ 预设皮肤
  - 只有选择女性时才显示“下一页”按钮（进入胸部设置）
- 第二页：
  - 胸部 scale 滑条：0.8–1.3，step 0.05，默认 1.0（MEDIUM）
  - “渲染女性身体”复选框，默认 true
- 确认：发送 `hu_0(gender, skin, lh_0)` 和 `hF(false)`，关闭菜单。
- **直接关闭菜单且没有确认**：`m_7379_()` 发送 `MALE + DEFAULT + new lh_0()`，即原版默认男性 + 默认皮肤。

我们当前的表单逻辑已经正确处理“关闭 = 男性 + 默认皮肤”，但还缺：
- 女性胸部连续滑条
- `RenderFemaleBody` 开关
- 出生/衣物状态 `DRESSED/NAKED`

---

## 3. 生育力模型（受孕前）

### 3.1 继承结构

```text
oa_0       生育力接口（周期、生殖健康、性欲）
  nO       基础生殖健康 + 周期计时器 nU
    nT     女性：周期、卵泡、排卵、卵子数
    oh_0   男性：精子浓度、精子活力、生殖健康

nN<T>      性别 + 性欲 + 生育力
  nQ       女性妊娠生命周期
  oe_0     男性妊娠关联（使哪些实体怀孕）
```

### 3.2 女性 `nT`

关键字段：

```text
afy   周期天数（默认 28）
afz   nP：REGULAR / IRREGULAR / HYPER_OVULATION / ANOVULATORY
afQ   本周期的开始日
afR   排卵日
afS   易孕窗口开始
afT   易孕窗口结束
afU   oi_0：MENSTRUATION / FOLLICULAR / OVULATION / LUTEAL
afV   雌激素样因子（0–3）
afW   孕激素样因子（0–3）
afX   当前卵子数
afs   生殖健康（0–1）
```

周期逻辑：

- `j(RandomSource)` 每次 tick：
  - 推进 `nU` 的“日”计时。
  - 第一天或周期结束：`a(day, random)` 开新周期。
  - 每天根据 `oi_0` 更新激素因子和健康。
  - 排卵日以 25% 概率增加一个卵子，直到该周期卵子上限。
- 阶段：
  - `MENSTRUATION` 前 5 天
  - `FOLLICULAR` 到排卵前
  - `OVULATION` 排卵日 +1 天
  - `LUTEAL` 排卵后到周期结束
- `uF()` = 在易孕窗口内。
- `uG()` = 排卵日当天（额外受孕加成）。
- `uD()` = 女性可受孕：非无排卵、概率 ≥0.75、雌激素 ≥0.8、孕激素 ≥0.4。
- `uE()` = 女性不孕：无排卵、健康 ≤0、或周期异常导致无卵。

默认 `nR` 参数：

```text
周期 28 天
REGULAR
最短周期 21 天
不规则抖动 5 天
排卵窗口前后余量 3 天
雌激素/孕激素灵敏度 1.0
排卵激素加成 0.4
健康恢复系数 0.1
受孕系数 0.5
卵子数：REGULAR 1–3，IRREGULAR 1–1，HYPER 2–4
```

预设生育力：

| 预设 | 周期 | 规律 | 卵子（REGULAR / HYPER） | 系数 |
|---|---|---|---|---|
| LOW | 28 | IRREGULAR | 1 / 1–2 | 低 |
| NORMAL | 28 | REGULAR | 1–3 / — | 默认 |
| HIGH | 26 | REGULAR | 1–2 / 2–3 | 高 |
| VERY_HIGH | 24 | HYPER_OVULATION | — / 3–4 | 很高 |

### 3.3 男性 `oh_0`

字段：

```text
agw  精子浓度（默认 40）
agx  精子活力（默认 0.75）
afs  生殖健康（默认 1.0）
```

- 每天恢复：浓度 + `agn`，活力 + `ago`，健康 + `agp`。
- 性行为/高潮消耗：浓度 −、活力 −、健康 −。
- `uD()` 可育：综合生育力 ≥0.85、浓度 ≥80% 上限、活力 ≥0.85。
- `uE()` 不育：健康 ≤0、浓度 ≤0、或活力 ≤0。
- 男性预设 `og_0`：
  - LOW: 浓度 15、活力 0.35、恢复 0.8 / 0.02 / 0.05
  - NORMAL: 默认 40 / 0.75 / 2.0 / 0.05 / 0.1 / 0.5
  - HIGH: 70 / 0.9 / 4.0 / 0.08 / 0.2 / 0.75
  - VERY_HIGH: 100 / 1.0 / 6.0 / 0.12 / 0.35 / 0.9

### 3.4 受孕 `nV`

门槛顺序：

1. 女性是否已怀孕（`uP()`）
2. 是否在易孕窗口（`uF()`）
3. 男性是否不育（`uE()`）
4. 女性是否不孕（`uE()`）
5. 每个卵子独立 roll

受孕概率：

```text
p = ((female.fertilityProfile.afH + male.fertilityProfile.agq) / 2)
  × ((female.reproductiveHealth + male.reproductiveHealth) / 2)
  × (male.spermScore() × maleFertileEffectMultiplier)
  + (female.isOvulationDay ? 0.4 : 0)
```

限制在 0–1。

- 卵子数 = `female.uO()`。
- 每个卵子以 p 成功。
- 如果 `forceFertilizationEggs` 配置为 true，则所有卵子直接受精。
- 受精卵可以单卵双胎：
  - split chance = `0.04 × femaleFertileEffectMultiplier`
  - 递归分裂，每个分裂再以 `splitChance²` 继续
  - 总胚胎数不超过 `maxBabiesInWomb`（默认 10）
- 结果 `nV.b`：
  - `success`
  - `embryos`
  - `splits`
  - `p`
  - 失败原因：`NOT_IN_FERTILE_WINDOW` / `MALE_INFERTILE` / `FEMALE_INFERTILE` / `ROLL_FAILED` / `IS_PREGNANT`

**当前 Bedrock 首版没有实现周期、卵子数、精子质量、单卵双胎。** 我们目前是直接固定概率/固定数量，这与原版差距很大。

### 3.5 受孕来源

`sd`：

```text
SEX
POTION
MOB_ATTACK
NATURAL_SPAWN
```

- `SEX`：玩家-玩家、玩家-村民等。
- `POTION`：药水/命令/感染。
- `MOB_ATTACK`：被僵尸/苦力怕/末影人/史莱姆攻击时，按概率感染；需要 `enablePregnancyByMobAttack=true`。
- `NATURAL_SPAWN`：自然生成怀孕个体。
- 攻击感染使用 `kN` 的“impregnation points”，不是一次直接怀孕；默认每 2400 tick 衰减。单次攻击的基础点数为 14：苦力怕 ×1.2、末影 ×3、龙 ×4、僵尸/人类/村民 ×2、史莱姆 ×1.3；`MONSTER` 再 ×1.2。
- 命令 `/preggo start`、`/preggo startat`、`/preggo dragon` 可强制设置起始阶段和最终阶段。

---

## 4. 妊娠生命周期

### 4.1 生命周期枚举

```text
rN: NOT_PREGNANT → INITIALIZING → ACTIVE → POST_PARTUM
rI: MISCARRIAGE / PARTUM
```

- `INITIALIZING`：已受精但尚未进入正式妊娠；默认等待 **2400 ticks**（`totalTicksToStartPregnancy`）。
- `ACTIVE`：正式妊娠，P0–P9。
- `POST_PARTUM`：产后阶段。

### 4.2 受孕数据 `rK`

```text
pregnancyType   sd（SEX / POTION / MOB_ATTACK / NATURAL_SPAWN）
fertilizedEggs  int
species         lZ（ZOMBIE / CREEPER / ENDER / VILLAGER / HUMAN / DRAGON / SLIME）
creature        lk_0（HUMANOID / MONSTER）
fatherId        Optional<UUID>
```

### 4.3 女性妊娠数据 `kT`

关键字段：

```text
Xh  daysPassed
Xj  pregnancyHealth（0–100）
Xk  pregnancyTimer（当前天计时）
Xl  currentPhase（P0–P9）
Xm  lastPhase（最终阶段，>= P4）
Xn  pregnancyPain（rQ）
Xo  phaseDays（rV，各阶段天数）
Xp  womb（si）
Xq  symptoms（sb）
Xr/Xs/Xt/Xu  craving/milking/bellyRubs/horny timers
Xv/Xw/Xx/Xy  craving/milking/bellyRubs/horny levels
Xz  craving type + species
XA  birth data（rB）
XB  birth client data（rB.a）
XC  babies born
XD  birth yaw
XE  post-birth ticks
XF  pregnancy activity stats
```

NBT 键：

```text
DataDaysPassed
DataPregnancyHealth
DataPregnancyTimer
CurrentPregnancyPhase
LastPregnancyPhase
DataPregnancyPain
DataBirthData
PregnancySymptomData
DataBabies
DaysByPhase
DataCraving / DataCravingTimer
DataMilking / DataMilkingTimer
DataBellyRubs / DataBellyRubsTimer
DataHorny / DataHornyTimer
DataPregnancyHealthTimer
CravingType / SpeciesType
PregnancyActivityStats
```

### 4.4 阶段天数 `rV`

- 默认总天数：`totalPregnancyDays = 50`（不是 70；`rV` 的 70 只是某些静态回退/初始值）。
- 每“天”默认 `totalTickByDays = 24000`，睡眠会推进。
- 阶段分布由最终阶段决定；例如最终 P9：
  - P0 5%、P1 5%、P2 10%、P3 10%、P4 10%、P5 10%、P6 10%、P7 10%、P8 15%、P9 15%
- 最终阶段 P4/P5/P6/P7/P8 使用不同分布；`rV` 内部保证总天数正好是 50。
- `kT.on()` 返回当前阶段应占天数；`kT.or()` 返回已过天数；`kT.os()` 返回总天数；`kT.pm()` 更新进度 0–1。
- `kT.ot()` 通过 `sc.b` 计算“妊娠推进速度/健康修正”，用于疼痛和分娩时长。

### 4.5 推进

`kD.ng()`（玩家妊娠系统）：

- 每 tick 增加 `pregnancyTimer`。
- 超过 `totalTickByDays` 后：
  - `pregnancyTimer = 0`
  - `daysPassed++`
  - 同步进度
  - 更新腹部碰撞/阶段身体
- 如果玩家有 `gradual_pregnancy_acceleration`，每天额外增加 `(1 + amplifier) × max(5, ticksPerDay/200)`。
- 当 `daysPassed >= 当前阶段总天数`，`kD.nh()` 进入下一阶段；到 P9 且满足条件后开始分娩。

### 4.6 分娩（原版）

玩家分娩控制器 `kY`：

1. **WATER_BREAKING**
   - 1200 ticks（`rO.WATER_BREAKING`）
   - 播放破水效果/音效，通知父亲
2. **PREBIRTH**
   - 时长 `rT.xn()`（当前阶段配置）
   - 设置 `PREBIRTH`，移除衣物，记录出生 yaw
3. **BIRTH**
   - 每次从子宫取出一个 `rz_0`
   - 生成 **baby item**（`gz_0.b(species, creature)`），带 `MotherUUID`/`FatherUUID`
   - 每个婴儿的出生时长由 `rB` 记录；默认 4 tick 左右（`rB.amw = 4`）
   - 每出生一个，重新创建下一个 `rB`；直到子宫空
4. **POSTBIRTH**
   - `rQ.POSTBIRTH`，时长 `rB.wx()` 或持久化 `ticksAfterBirth`
   - 结束后 `pD()`：恢复 `DRESSED`、进入产后、设置泌乳/康复效果

PreggoMob 分娩 `lN` 逻辑相同，但产出的也是 baby item，并在产后死亡/移除。

**原版不是直接生成幼年实体。** 原版产子结果是带父母 UUID 的 baby item，由玩家使用/放置后生成对应幼年实体。  
我们当前工程明确选择 **direct offspring** 是产品决策，不是原版行为，应在文档和测试中明确标注。

### 4.7 产后和泌乳

- `rJ`：`MISCARRIAGE` / `PARTUM`
- `rH`：
  - 泌乳等级 0–`LACTATION.max`
  - 每 `postBirthLactationCooldown`（默认 1200）tick 提升一级
  - 总持续 `totalTicksPostPartumLactation`（默认 24000）
  - 泌乳类型 = 物种（人/僵尸/苦力怕/末影/史莱姆）
- 产后：
  - `totalTicksOfPostPregnancyPhase = 12000`
  - `maternity` 效果
  - `rehabilitation` 效果
  - 期间再次受孕可能被阻止/限制

### 4.8 疼痛、症状、子宫

**疼痛 `rO`**：

| 疼痛 | 类型 | 可致失能 | 说明 |
|---|---|---|---|
| MORNING_SICKNESS | COMMON | 是 | 晨吐 |
| FETAL_MOVEMENT | COMMON | 否 | 胎动 |
| CONTRACTION | COMMON | 是 | 宫缩 |
| MISCARRIAGE | MISBIRTH | 是 | 流产 |
| WATER_BREAKING | LABOR | 否 | 破水 |
| BIRTH | LABOR | 是 | 分娩 |
| PREBIRTH | LABOR | 是 | 产前 |
| POSTBIRTH | LABOR | 是 | 产后 |
| BACK_PAIN | COMMON | 否 | 背痛 |

**症状 `rY`**：

```text
CRAVING     渴望（甜/酸/咸/辣）
MILKING     泌乳
BELLY_RUBS  摸肚子
HORNY       发情
```

- 每个症状有等级和计时；由 `sb` 存储。
- 渴望会继承父亲物种（30% 概率），并影响可接受食物表。
- 发情会把性欲拉到 20。

**子宫 `si`**：

- `List<rz_0>` + 原始数量 + 刺激度。
- 健康状态：`HEALTHY` / `STRESSED` / `OVERLOADED`
- 拉伸等级：`NONE` / `SLIGHT` / `MODERATE` / `SEVERE` / `DANGEROUS`
- 默认最大 10 个；`safeBabiesCountInWomb` 默认 10；`enableDeathByBellyBurst` 默认 false。
- 过多会触发 `belly_pressure`、`irritated_womb`、疼痛、死亡（配置开启时）。
- 支持单卵双胎复制 `si.l(random)`。

### 4.9 妊娠限制

配置默认：

```text
enableBellyColisionsForPlayer = false
enableBellyColisionsForPreggoMob = false
maxPregnancyPhaseToUseElytras = P6
maxPregnancyPhaseToRideLivingEntities = P6
maxPregnancyPhaseToMountEntities = P6
enablePregnancyByMobAttack = true
maxBabiesInWomb = 10
safeBabiesCountInWomb = 10
enableDeathByBellyBurst = false
totalTicksMovingToStartBackPain = 4800
backPainFactorDueToMovingPerPhase = 0.05
totalTicksToReduceImpregnationPoints = 2400
```

### 4.10 妊娠效果

`gn_0` 62 个，按族分组：

- 阶段：`pregnancy_p0` … `pregnancy_p9`
- 通用：`pregnancy_resistance`、`pregnancy_healing`、`pregnancy_harming`、`pregnancy_delay`、`pregnancy_acceleration`、`gradual_pregnancy_acceleration`
- 症状：`morning_sickness`、`fetal_movement`、`contraction`、`craving`、`back_pain`、`belly_pressure`、`belly_rubs`、`horny`、`lactation`、`maternity`、`water_breaking`、`prebirth`、`birth`、`postbirth`
- 妊娠风险：`miscarriage`、`trauma`、`rehabilitation`、`eternal_pregnancy`、`irritated_womb`
- 物种感染：`impregnantion`、`zombie_impregnation`、`creeper_impregnation`、`ender_impregnation`、`villager_impregnation`、`slime_impregnation`、`ender_dragon_impregnation`
- 满载：`full_of_zombies`、`full_of_creepers`、`full_of_enders`、`full_of_slimes`
- 生育：`fertility`、`fertile`、`infertility`、`infertile`、`menstruation`
- 其他：`baby_duplication`、`metabolism_control`、`poison_immunity`、`wither_immunity`、`zero_gravity_belly`、`ender_dragon_pregnancy`、`ender_dragon_recognition`、`ender_essence`、`ender_dragon_essence`、`daddy_is_here`

---

## 5. 实体族

### 5.1 实体总数

`gh_0` 共 102 个 id：

- 98 个生物/PreggoMob
- 4 个非生物：`belly_part`、`dynamic_belly_part`、`explosive_dragon_fireball`、`explosive_chemiball`

### 5.2 种族矩阵

每个种族有 hostile / tamable 两条线；hostile 的怀孕变体只做 **P3/P5/P7**，tamable 的怀孕变体做 **P0–P9**。

| 种族 | Hostile 基础 | Hostile 怀孕 | Tamable 基础 | Tamable 怀孕 |
|---|---|---|---|---|
| Zombie girl | `nB` | `nA` P3/P5/P7 | `nE` | `nD` P0–P9 |
| Humanoid creeper | `ms_0` | `mu_0` P3/P5/P7 | `mB` | `mD` P0–P9 |
| Monster creeper | `mt_0` | `mv_0` P3/P5/P7 | `mC` | `mE` P0–P9 |
| Humanoid slime | `nh_0` | `nj_0` P3/P5/P7 | `nr_0` | `nt_0` P0–P9 |
| Monster slime | `ni_0` | `nk_0` P3/P5/P7 | `ns_0` | `nu_0` P0–P9 |
| Ender woman | `mO` | `mP` P3/P5/P7 | `mS` | `mT` P0–P9 |

其他：

- `nC` `ill_zombie_girl`
- `my_0` `ill_humanoid_creeper_girl`
- `mz_0` `ill_monster_creeper_girl`
- `nm_0` `ill_humanoid_slime_girl`
- `mQ` `ill_monster_ender_woman`
- `kv_0` `scientific_illager`（商人/弩手）
- `ku_0` `reproduction_witch`（远程攻击）
- `nI` `impregnator_spirit`
- `kp_0` / `ks_0` 腹部部件
- `nG` / `nF` 爆炸投射物

### 5.3 基础实体 `lG`

- `PathfinderMob`，实现 `jN`、`ls_0`。
- 保存物种 `lZ`、生物类型 `lk_0`。
- 有 owner UUID、tamed 标志、移动状态 `lF`（WAITING / FOLLOWING / WANDERING）。
- 有背包/装备/菜单（`lu_0`、`lB`、`lE`）。
- 支持交互、繁殖、产子、骑乘、物品拾取。
- 有 `AnimationState` 和 `m_7822_` 动画触发；原版实体本质上是 **vanilla HumanoidModel + 贴图 + 状态动画**，jar 内没有自定义 geo/animation。

### 5.4 生成蛋和 baby item

- 102 个实体 id 中，`gj_0` 注册了 93 个生成蛋。
- 原版 baby item 映射 `gz_0`：
  - Human → `baby_human`
  - Zombie → `baby_zombie`
  - Creeper humanoid/monster → `baby_humanoid_creeper` / `baby_creeper`
  - Ender humanoid/monster → `baby_humanoid_ender` / `baby_ender`
  - Villager → `baby_villager`
  - Slime humanoid/monster → `baby_humanoid_slime` / `baby_slime`
- 死胎：`dead_*_fetus`。
- 乳汁/标本：`*_breast_milk_bottle`、`*_cum_specimen_tube`。
- 这说明原版的“后代”是一个完整物品/实体生命周期，不是单纯生成一个幼年实体。

---

## 6. 物品、方块、菜单、命令

### 6.1 物品（`gj_0`）

约 215 个显式注册，主要包括：

- 93 个生成蛋（102 个实体 id 中并非每个都有生成蛋）
- 食物/饮品：热酱、腌黄瓜、柠檬糖、辣椒、薯条、苹果糖、脑、活化火药、末影史莱姆冻、紫颂果、腐肉/蜘蛛眼变体
- 乳汁瓶：human/zombie/creeper/ender/slime
- 标本管：human/zombie/creeper/ender/villager/slime + enhanced/infertile
- 胎儿：baby_* / dead_*_fetus
- 孕妇/ maternity 护甲：female_* / maternity_p1–p4 / belly_shield_p5–p9
- 护膝：leather/chainmail/iron/gold/diamond/netherite
- 工具/杂项：`specimen_tube`、`ropes`、`minepreggo_official_banner_pattern`、`naked_belly_banner_pattern`
- 方块物品：`medical_table`、`baby_ender_dragon_block`、`explosive_dragon_fireball`、`explosive_chemiball`

> 调研笔记里的“501 物品”需要重新审计；`gj_0` 的显式 item id 是 215 左右。501 可能统计了变体/内部注册/其他注册表，不应直接当移植清单。

### 6.2 方块

- `medical_table`：检查/治疗/产检
- `chili_peppers`
- `cucumbers`
- `baby_ender_dragon_block`

### 6.3 菜单

`gm_0` 149 个：

- 每个 PreggoMob 家族 × P0–P9 ×（主菜单 + 背包）≈ 大量
- 玩家初始设置
- 玩家设置
- 产检
- 交易
- 请求性行为等

### 6.4 命令

原版命令：

```text
/preggo start <target> <species> <creature> [babies]
/preggo startat <target> <species> <creature> <startPhase> <finalPhase>
/preggo dragon <target>
/preggo end <target>
/preggo birth <target>
/preggo relievewomb <target>
/preggo gender <target> <gender> [force]
/preggo pain <pain>
/preggo clearpain <target>
/preggo symptom <symptom>

/anim play <animation> [target]
/anim stop [target]
/anim list
```

`startat` 的 `finalPhase` 不得低于 P4；`startPhase <= finalPhase`。

---

## 7. 数据与资源

`data/minepreggo/`：

```text
advancements 45
recipes      122
loot_tables  13
structures   1（.nbt）
damage_type  5
worldgen     3（+ biome modifier 相关）
tags         20
forge        9
loot_modifiers 4
```

`assets/minepreggo/`：

```text
textures 519
models   230（主要是 item 模型）
sounds   21
lang     6
particles 3
shaders  8
```

关键结论：

- **jar 里没有实体 geo/animation**。
- 实体外观来自 vanilla `HumanoidModel` / `PlayerModel` + 贴图 + 状态驱动的动画。
- 玩家女性身体来自 `bP.a/bN/bO`（DEFAULT）和 `bP.b/bQ/bR`（PREDEFINED）渲染层。
- Bedrock 必须自己重建 humanoid geometry + 皮肤层；不能“直接复刻 Minepreggo 的 geo”。

---

## 8. NoN 1.5.3 交叉笔记

NoN 是另一个模组，不是 Minepreggo 的一部分。这里只记录我们准备借用的交互/产子模型。

### 8.1 结构

`.work/non_src` 201 个文件（mod 源码），包：

```text
com.nonid               36
com.nonid.client        29
com.nonid.network       24
com.nonid.mixin         20 + client 11
com.nonid.integration   16
com.nonid.data          14
com.nonid.api           12
com.nonid.effect        7
com.nonid.pack          7
com.nonid.recipe        6
com.nonid.item          3
com.nonid.entity        2
com.nonid.potion        2
com.nonid.particle      1
com.nonid.sound         1
```

### 8.2 玩家状态

接口：

```text
GenderHolder:  mask 0/1/2/3（NONE/MALE/FEMALE/BOTH）
EnergyHolder:  energy 0–200；初始 90；max 200
LiquidHolder:  liquid 0–capacity；默认 200 ml；composition EMPTY/MIXED/ENTITY
MessHolder:    V/A/M 三种 mess
PregnancyHolder: pregnantEntityTypeId, endTick, pendingHatch, variant, offspringCount
DestroyedSkinHolder: stage 0–4, damage
```

默认配置：

```text
gender male 48 / female 47 / both 5
player default female, allow change anytime
require gender selection on join = false
allowed starting mask = 7
energy max 200, initial 90, gain rate 1.0
near-animation energy ×3
aura multipliers 2 / 5 / 10
liquid capacity 200 ml, decay 1.0/s
pregnancy chance 5%
pregnancy duration 3 minutes
offspring 1 (1–16)
birth mode direct
egg hatch 60 s
```

### 8.3 动画/阶段数据

NoN 的数据驱动文件：

- `non_entity_profiles`：每个实体的受孕率、子代数量、birth_entity、birth_mode、gender_spawn、egg 参数
- `afw_animdefs`：
  - `non_peak`：峰值阶段
  - `escapable`：可挣脱阶段
  - `manual_peak`：手动峰值规则（held_item / priority / prop）
  - `actors` / `entity_types` / `age`：动画参与者资格
  - `sound_effects`：birth / reactiveimpact 提示点

### 8.4 交互状态机

- **Gather**：AI 接近玩家；`NonGatherSystem` 管理 session、距离、视线、超时、加入、取消。
- **Attack**：攻击/战败/挣脱；`NonAttackSystem` 管理攻击结果、逃脱伤害、冷却。
- **Voluntary**：自愿交互；玩家发起，服务端匹配动画/actor。
- **Peak**：按动画定义的峰值阶段触发；液体/XP/统计结算。
- **Birth**：在第 2/3 阶段播放 birth 动画；`direct` 直接生成子代，`egg` 生成蛋实体。
- **Escapable**：某些阶段不可挣脱；由 `NonEscapableStages` 决定。
- **StageProgress**：服务端推进阶段并同步客户端。

### 8.5 与 Minepreggo 的差异

| 项目 | Minepreggo 1.3.6 | NoN 1.5.3 |
|---|---|---|
| 性别 | 单人 `MALE/FEMALE` | mask，可 BOTH |
| 妊娠时间 | 50 个游戏日（每天 24000 ticks） | 默认 3 分钟 |
| 妊娠阶段 | P0–P9 + 疼痛/症状/子宫 | 动画阶段 + 峰值/分娩 |
| 受孕 | 周期、卵子、精子、单卵双胎 | 峰值概率 + profile |
| 产子 | baby item | `direct` 或 `egg` |
| 外观 | vanilla player model + bP/bN/bO | 外部动画包/模型 |
| 交互 | 少量 GUI/命令 | 完整 gather/attack/voluntary/peak |
| 数据 | NBT capability + 大量效果 | NBT + 数据驱动 JSON |

---

## 9. 当前 Bedrock 工程的对应关系

### 9.1 已对齐

- 性别两态和原始默认值（关闭菜单 = 男性 + DEFAULT）。
- `lg_0` 的 DEFAULT / PREDEFINED 两模式。
- 女性身体 `bP.a/bN/bO`（DEFAULT）和 `bP.b/bQ/bR`（PREDEFINED）。
- P0–P9 阶段几何的 Java→Bedrock 坐标转换。
- 服务端驱动外观层、2 tick 重发、重生/换维度刷新。

### 9.2 明确偏离

| 项目 | 原版 | 当前 Bedrock | 说明 |
|---|---|---|---|
| 妊娠时长 | 50 天 × 24000 ticks | `GESTATION_MS = 180000`（3 分钟） | 3 分钟来自 NoN 默认，不是 Minepreggo |
| 受孕前等待 | 2400 ticks INITIALIZING | 立即 ACTIVE | 需要补 |
| 产子 | baby item | 直接生成幼年实体 | 产品决策；必须标注 |
| 胸部 | 0.8–1.3 连续 scale + 渲染开关 | 0–5 整数 | 需要改 UI/动画 |
| 生育力 | 周期/卵子/精子/健康/单卵双胎 | 未实现 | 最大机制缺口 |
| 疼痛/症状/子宫 | 完整 | 未实现 | 需要状态机 |
| 产后/泌乳 | 完整 | 未实现 | 需要阶段 |
| PreggoMob | 完整种族/驯服/菜单/繁殖 | 只有 zombie girl 基础实体 | 需要扩展 |
| 衣物/裸体状态 | DRESSED/NAKED + 移除护甲 | 未实现 | 需要同步 |
| 僵尸少女阶段 | P0–P9 实体变体/贴图 | 几何已导入但未接线 | 下一步 |

### 9.3 需要先决定

1. **妊娠时间轴到底以谁为准**：
   - 严格 Minepreggo：50 天 + 2400 ticks 初始延迟 + 分娩阶段。
   - NoN 风格：3 分钟 + 峰值直接结算。
   - 两者混用会产生“时间、疼痛、产子”不一致。
2. **产子结果**：
   - 严格原版 = baby item。
   - 已确认产品需求 = direct offspring。
   - 建议保留 direct，但在文档中明确“非原版产物”。
3. **胸部 scale**：
   - 如果严格原版，把 `minepreggo:chest` 从 0–5 改为 0.8–1.3 浮点，并增加 `render_female_body`。
   - 这会改变现有动画 `chest.size1..5` 的语义。

---

## 10. 建议的下一批工作

按“先核心状态机，后内容量”的顺序：

1. **妊娠时间轴重构**
   - `INITIALIZING`（2400 ticks）→ `ACTIVE` → `POST_PARTUM`
   - 50 天 × 24000 ticks；睡眠推进
   - 阶段天数表 `rV` 的最终阶段分布
2. **生育力**
   - 女性 28 天周期、四个阶段、易孕窗口、卵子数
   - 男性精子浓度/活力/健康
   - `nV` 受孕公式 + 单卵双胎
3. **妊娠状态**
   - `kT` 等价状态：天数、健康、疼痛、症状、子宫
   - P0–P9 阶段切换与疼痛/症状效果
4. **分娩**
   - 破水 → 产前 → 逐个生产 → 产后
   - direct offspring 适配层；保留原版 baby item 数据映射
5. **产后/泌乳**
   - `PARTUM/MISCARRIAGE`、泌乳等级、 maternity/rehabilitation
6. **外观细化**
   - 0.8–1.3 胸部 scale + render body
   - DRESSED/NAKED、护甲限制
7. **PreggoMob**
   - zombie girl P0–P9 实体变体/阶段贴图
   - 驯服/跟随/背包/菜单/繁殖
8. **NoN 交互层**
   - 只保留 energy/liquid/peak/escape/阶段，不复制其动画引擎
   - 峰值调用 Minepreggo 受孕核心
