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

## 当前状态

```text
minepreggo:gender   0 = male, 1 = female
minepreggo:skin     0 = DEFAULT, 1 = PREDEFINED
```

- 首次选完性别后弹出皮肤类型：`默认（玩家皮肤）` / `预设（女性 Alex / 男性 Steve）`
- 随时可执行：

```text
/scriptevent minepreggo:skin
/scriptevent minepreggo:skin default
/scriptevent minepreggo:skin predefined
```

- 默认值为 `DEFAULT`；如果完全关闭选择界面，等价于原始逻辑的男性 + 默认皮肤。

## 几何与贴图

| 模式 | 基础模型 | 女性身体/阶段 | 贴图 |
|---|---|---|---|
| `default` | male classic / female slim，玩家皮肤 | `bP.a`/`bN`/`bO` 64×64 | `Texture.default` |
| `predefined` | male classic Steve / female slim Alex | `bP.b`/`bQ`/`bR` 64×128 | Steve / Alex + `alex_extra` / `alex_pN_extra` |

- `default` 女性身体层是 bP.a/bN/bO，使用玩家皮肤 UV。
- `predefined` 女性身体层是 bP.b/bQ/bR，使用 Alex extra 贴图。
- `predefined` 男性没有女性身体层，只换 Steve 基础贴图。
- 两种模式各自有独立根骨骼；服务端动画只显示当前模式的 base/body/stage。

## 坐标转换

Java 人形 Y 轴从肩线向下，Bedrock 从脚向上：

```text
pivot_y = 24 - java_y
cube_bottom = pivot_y - (cube_y + cube_height)
rotation = [-deg(rx), deg(ry), -deg(rz)]
```

Java 旋转是弧度，Bedrock geometry 是角度；已修正。

## 驱动

服务端 `appearance.js` 按 `gender + skin` 选择：

```text
gender_male_default / gender_female_default
gender_male_predefined / gender_female_predefined
chest.off / chest.size1..5
belly.off / belly.pN_default / belly.pN_predefined
```

仍使用参考性别插件的分层方式：

- 自定义 controller + 带 controller 的 `/playanimation` 兜底
- 没有普通 `playAnimation` 兜底
- 2 tick 重发
- 重生、换维度、新玩家加入时重发

## 文件

| 文件 | 作用 |
|---|---|
| `resource_pack/entity/player.entity.json` | 4 套基础 geometry、2 套身体、20 套阶段、贴图 |
| `resource_pack/models/entity/player.geo.json` | male/female × default/predefined |
| `resource_pack/models/entity/minepreggo_player.geo.json` | female_body + belly_pN × 2 模式 |
| `resource_pack/animations/minepreggo_player.animations.json` | 31 条外观动画 |
| `resource_pack/render_controllers/player_appearance.render_controllers.json` | 30 个 render controller |
| `behavior_pack/scripts/minepreggo/appearance.js` | 读取 gender/skin/pregnant/stage |
| `behavior_pack/scripts/minepreggo/state.js` | 性别表单 + 皮肤类型表单 |
| `behavior_pack/scripts/minepreggo/bootstrap.js` | `/scriptevent minepreggo:skin` |

## 已知差异

- 原始 `DEFAULT` 皮肤模型类型由玩家皮肤（slim/classic）决定；Bedrock 服务端拿不到皮肤模型类型，因此 default 固定女性 slim、男性 classic。
- 护甲、披风、第一人称仍可能穿模。
