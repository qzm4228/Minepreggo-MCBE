# 僵尸少女模型与纹理

## 来源

Minepreggo 1.3.6 客户端模型 `cZ.java`：

- `cZ.a(...)`：共享 humanoid 骨架
- `cZ.aF()`：基础（未怀孕）僵尸少女
- `cZ.bh()`–`cZ.bq()`：P0–P9 妊娠阶段
- `cZ` 的头部/帽子同时作为表情覆盖层的基础

贴图：

```text
.work/mod/assets/minepreggo/textures/entity/preggo/zombie/
  zombie_girl.png / zombie_girl_naked.png
  zombie_girl_p0.png ... zombie_girl_p9.png
  zombie_girl_p0_naked.png ... zombie_girl_p9_naked.png
  ill_zombie_girl.png
  expressions/*.png（19 张）
```

全部为 **128×128 RGBA**，不是 64×64。

## 实现方式：animation + 服务端 playAnimation

和 Advoreture `gender_pack` 的 chest / belly 一样：

```text
geometry 层（12）
  base / P0–P9 / expression

texture 层（43）
  42 张原版贴图 + 1 张透明空表情

render controller（12 个成人 + 1 个 baby）
  base / P0–P9 / expression / baby
  只负责绑定 geometry + texture array

body animation（11）
  body_base / body_p0 ... body_p9
  选中 root scale = 1，其他 root scale = 0

服务端 playAnimation
  controller = minepreggo:zombie_body
  根据 zombie_pregnant / zombie_stage / zombie_form 选择 body_base / body_pN
```

不是 `part_visibility` 拼条件；部件显示由 root scale 动画控制。

## 模型

`resource_pack/models/entity/zombie_girl.geo.json`：

```text
geometry.minepreggo.zombie_girl              基础
geometry.minepreggo.zombie_girl_p0 ... _p9   P0–P9
geometry.minepreggo.zombie_girl_expression   头/帽表情覆盖层
```

每个 geometry 有独立 root：

```text
zg_base_root
zg_p0_root ... zg_p9_root
zg_expr_root
```

- 骨架：`root → player → waist`；`head/hat/body/rightarm/leftarm` 跟随 `waist`；`rightleg/leftleg` 跟随 `player`。
- 手臂在 Java 中约 90° 前伸；Bedrock 几何与 `idle`/`walk` 动画基线均为 90°。
- 胸部、腹部、胎动、臀部、P7–P9 extra 层按原版保留。
- 表情几何只保留 `head`/`hat`，向外 inflate 0.01，避免 z-fighting。

## 纹理

`resource_pack/textures/entity/minepreggo_custom/`：

```text
zombie_girl.png / zombie_girl_naked.png
zombie_girl_p0.png ... p9.png
zombie_girl_p0_naked.png ... p9_naked.png
ill_zombie_girl.png
expressions/zombie_girl_*.png（19）
empty.png（透明空表情）
```

共 **43 张**：

- 42 张来自原版
- `empty.png` 是内部透明占位，用于 expression=0

## 实体属性

`behavior_pack/entities/zombie_girl.json`：

| 属性 | 类型 | 默认 | 作用 |
|---|---|---|---|
| `minepreggo:zombie_pregnant` | bool | false | 是否使用妊娠阶段 |
| `minepreggo:zombie_stage` | int 0–9 | 0 | P0–P9 |
| `minepreggo:zombie_naked` | bool | false | 穿衣/裸体纹理 |
| `minepreggo:zombie_form` | int 0–1 | 0 | normal / ill |
| `minepreggo:zombie_expression` | int 0–19 | 0 | 0=无表情；1–19=表情 |

`client_sync` 全部为 true。

## 服务端动画选择

`bootstrap.js` 中：

```text
form == 1 或 !pregnant  -> body_base
pregnant && stage N     -> body_pN
```

通过：

```text
target.playAnimation(animation, {
  players: world.getAllPlayers(),
  blendOutTime: 999999,
  controller: "minepreggo:zombie_body"
})
```

失败时执行：

```text
playanimation @s <animation> none 999999 "0" minepreggo:zombie_body
```

动画在以下时机重新应用：

- 生成僵尸少女
- `entitySpawn` / `entityLoad`
- 命令切换阶段/形态
- 每 20 tick 扫描一次已加载的僵尸少女（只在状态变化时重发）

## 动画文件

`resource_pack/animations/zombie_girl.appearance.animations.json`：

```text
body_base:
  zg_base_root = 1
  zg_p0..p9_root = 0

body_p5:
  zg_base_root = 0
  zg_p5_root = 1
  其他 = 0
```

`body_base` 同时用于普通 base 和 ill；ill 只是 base texture array 换成 `ill_zombie_girl.png`。

## 纹理数组

- base：`[default, naked, ill, ill]`，索引 `form * 2 + naked`
- P0–P9：`[pN, pN_naked]`，索引 `naked`
- expression：`[expr_none, expr_1 ... expr_19]`，索引 `expression`

这样：

- 单个阶段只有一个 geometry root 显示
- 裸体只切 texture，不复制 geometry
- ill 只切 base texture
- 表情单独一层，不参与身体阶段

## 测试命令

先靠近并瞄准一个 `minepreggo:zombie_girl`：

```text
/scriptevent minepreggo:zombie_stage 0
/scriptevent minepreggo:zombie_stage 5
/scriptevent minepreggo:zombie_stage 9

/scriptevent minepreggo:zombie_naked true
/scriptevent minepreggo:zombie_naked false

/scriptevent minepreggo:zombie_form normal
/scriptevent minepreggo:zombie_form ill

/scriptevent minepreggo:zombie_expression 6
/scriptevent minepreggo:zombie_expression face_hostil
/scriptevent minepreggo:zombie_expression 0

/scriptevent minepreggo:zombie_reset
```

注意：

- `zombie_stage 0` 是 **P0**，不是基础形态。
- `zombie_reset` 回到基础未怀孕形态。
- `ill` 目前只切换贴图，不切换 AI/实体类型。
- 表情序号与 `expressions` 文件一一对应（1=closed_eyes，6=face_hostil，19=face_surprised2）。

## 验证

```text
python tools_py/import_zombie_girl.py
python tools_py/validate_zombie_girl.py
python tools_py/validate_content.py
```

当前校验覆盖：

- 12 个 geometry 与独立 root
- 43 张 128×128 贴图
- 12 个成人 render controller + 1 个 baby controller + texture array
- 11 条 body animation
- 实体 animations 映射中的 body_base/body_p0–p9
- `idle_walk` 注册
- 5 个僵尸少女实体属性及范围
- 手臂 90° 前伸

## 当前限制

- 实体妊娠状态还没接入：阶段/穿衣/表情目前通过命令测试，后续由妊娠系统写入属性。
- 护甲层（inner/outer armor）尚未在 Bedrock 自定义实体上还原。
- 表情覆盖层只做手动切换；原版自动情绪/疼痛映射还没接。
- 原版 hostile/tamable/ill 是不同实体；当前用一个实体 + `zombie_form` 做视觉覆盖，行为 AI 仍是首版僵尸少女。
- 服务端首次应用动画前会有一帧所有 root 可见；生成/加载后立刻应用 base 动画。
