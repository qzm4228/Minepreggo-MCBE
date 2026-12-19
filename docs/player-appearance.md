# 玩家外观（严格按 Minepreggo 原始皮肤类型）

## 原始逻辑

Minepreggo 的 `lg_0` 只有两种皮肤类型：

| 类型 | 含义 | 女性 | 男性 |
|---|---|---|---|
| `DEFAULT` | 玩家自己的皮肤 | `bP.a` / `bN` / `bO`，64×64 | 原版玩家模型 + 玩家皮肤 |
| `PREDEFINED` | 预设皮肤 | Alex + `bP.b` / `bQ` / `bR`，64×128 extra | Steve + 原版玩家模型 |

不是三选一的 “own / Steve / Alex”，而是：

- **默认**：玩家自己的皮肤
- **预设**：女性 Alex，男性 Steve
- **预设 + 裸体**：女性 Alex naked + `alex_extra_naked` / `alex_pN_extra_naked`，男性 Steve naked

## 当前状态

```text
minepreggo:gender     0 = male, 1 = female
minepreggo:skin       0 = DEFAULT, 1 = PREDEFINED
minepreggo:clothing   0 = dressed, 1 = naked
minepreggo:chest      0.8–1.3（原版 kF scale）
```

- 首次选完性别后弹出皮肤类型：`默认（玩家皮肤）` / `预设（女性 Alex / 男性 Steve）`
- 随时可执行：

```text
/scriptevent minepreggo:skin
/scriptevent minepreggo:skin default
/scriptevent minepreggo:skin predefined
/scriptevent minepreggo:clothing dressed
/scriptevent minepreggo:clothing naked
/scriptevent minepreggo:chest 1.0
```

- 默认值为 `DEFAULT`；如果完全关闭选择界面，等价于原始逻辑的男性 + 默认皮肤。
- `clothing` 只影响 `PREDEFINED`；`DEFAULT` 使用玩家自己的皮肤。

## 几何与贴图

| 模式 | 基础模型 | 女性身体/阶段 | 贴图 |
|---|---|---|---|
| `default` | male classic / female slim，玩家皮肤 | `bP.a`/`bN`/`bO` 64×64 | `Texture.default` |
| `predefined` | male classic Steve / female slim Alex | `bP.b`/`bQ`/`bR` 64×128 | Steve / Alex + `alex_extra` / `alex_pN_extra` |
| `predefined_naked` | male classic Steve / female slim Alex | `bP.b`/`bQ`/`bR` 64×128 | Steve naked / Alex naked + `alex_extra_naked` / `alex_pN_extra_naked` |

- `default` 女性身体层是 bP.a/bN/bO，使用玩家皮肤 UV。
- `predefined` 女性身体层是 bP.b/bQ/bR，使用 Alex extra 贴图。
- `predefined_naked` 复用同一 geometry，只换成 naked 贴图。
- 三种模式各自有独立 root；服务端动画只显示当前模式的 base/body/stage。
- 每种模式都保留 `male` / `female` 基础模型、`female_body` 和 20 个 P0–P9 阶段层。

## 坐标转换

Java 人形 Y 轴从肩线向下，Bedrock 从脚向上：

```text
pivot_y = 24 - java_y
cube_bottom = pivot_y - (cube_y + cube_height)
rotation = [-deg(rx), deg(ry), -deg(rz)]
```

Java 旋转是弧度，Bedrock geometry 是角度；已修正。

## 驱动

服务端 `appearance.js` 按 `gender + skin + clothing + pregnant + stage` 选择：

```text
gender_male_default / gender_female_default
gender_male_predefined / gender_female_predefined
gender_male_predefined_naked / gender_female_predefined_naked
chest.off / chest.c0 ... chest.c10
belly.off
belly.pN_default / belly.pN_predefined / belly.pN_predefined_naked
```

- `chest.c0..c10` 对应 0.80, 0.85, …, 1.30。
- 仍然使用参考性别插件的分层方式：
  - 自定义 controller + 带 controller 的 `/playanimation` 兜底
  - 没有普通 `playAnimation` 兜底
  - 2 tick 重发
  - 重生、换维度、新玩家加入时重发

## 文件

| 文件 | 作用 |
|---|---|
| `resource_pack/entity/player.entity.json` | 6 套基础 geometry、3 套身体、30 套阶段、28 个贴图 alias |
| `resource_pack/models/entity/player.geo.json` | male/female × default/predefined/predefined_naked |
| `resource_pack/models/entity/minepreggo_player.geo.json` | female_body + belly_pN × 3 模式 |
| `resource_pack/animations/minepreggo_player.animations.json` | 49 条外观动画 |
| `resource_pack/render_controllers/player_appearance.render_controllers.json` | 43 个 render controller |
| `behavior_pack/scripts/minepreggo/appearance.js` | 读取 gender/skin/clothing/chest/pregnant/stage |
| `behavior_pack/scripts/minepreggo/state.js` | 性别表单 + 皮肤类型表单 |
| `behavior_pack/scripts/minepreggo/bootstrap.js` | `/scriptevent minepreggo:skin` / `clothing` / `chest` |

## 已知限制

- 原始 `DEFAULT` 皮肤模型类型由玩家皮肤（slim/classic）决定；Bedrock 服务端拿不到皮肤模型类型，因此 default 固定女性 slim、男性 classic。
- 护甲、披风、第一人称仍可能穿模。
- `chest.c0..c10` 只缩放 boobs，不包含原版 `kG` 的 yOffset/separation 曲线。
- `render_female_body` 开关尚未接入。
