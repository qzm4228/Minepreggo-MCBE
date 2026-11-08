# 僵尸娘模型

## 来源

Minepreggo 1.3.6 客户端模型 `cZ.java`：

- `cZ.a(...)`：共享 humanoid 骨架
- `cZ.aF()`：基础僵尸娘
- `cZ.bh()`–`cZ.bq()`：P0–P9 妊娠阶段

贴图位于：

```text
.work/mod/assets/minepreggo/textures/entity/preggo/zombie/
  zombie_girl.png
  zombie_girl_p0.png ... zombie_girl_p9.png
```

尺寸是 **128×128**，不是 64×64。

## 当前实现

- `tools_py/import_zombie_girl.py` 解析 `cZ`，生成：
  - `geometry.minepreggo.zombie_girl`
  - `geometry.minepreggo.zombie_girl_p0` … `_p9`
- 基础实体暂时只使用 base geometry；P0–P9 geometry/贴图已经生成，等僵尸娘妊娠状态接线后再切换。
- 骨架：
  - `root` → `player` → `waist`
  - `head` / `hat` / `body` / `rightarm` / `leftarm` 跟随 `waist`
  - `rightleg` / `leftleg` 跟随 `player`
- Java 僵尸娘手臂在模型里旋转约 90°（前伸）；Bedrock 几何已转为 `rotation: [90, 0, 0]`。
- `idle` / `walk` 动画的手臂基线同步为 90°，否则会把前伸手臂拉回垂下。
- `right_arm` / `left_arm` / `right_leg` / `left_leg` 已映射为当前动画使用的 `rightarm` / `leftarm` / `rightleg` / `leftleg`。

## 坐标转换

与玩家层相同：Java Y 向下、Bedrock Y 向上。

```text
pivot_y = 24 - java_y
cube_bottom = pivot_y - (cube_y + cube_height)
rotation = [-deg(rx), deg(ry), -deg(rz)]
```

## 验证

```text
python tools_py/validate_zombie_girl.py
```

会检查：

- base + P0–P9 geometry 存在
- 128×128 贴图
- 头部/身体/四肢骨骼
- 手臂 90° 前伸
- `idle_walk` controller 已注册在 `animations` 映射中
- 不再出现非法的 `description.animation_controllers`

## 当前限制

- 实体目前只显示基础僵尸娘；P0–P9 阶段模型尚未接入实体状态。
- 性交/表情动画仍是首版简化版，不是 Minepreggo 的全部动画/表情。
