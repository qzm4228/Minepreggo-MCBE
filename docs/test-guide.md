# 第一条可玩线 · 测试指南

> **私有开发构建，不对外分发。** Minepreggo 资产为 ARR；NoNpack 内容按 CC BY-NC-SA 处理。
> 目标：验证“性别 → 互动 → 受孕 → 妊娠 → direct 产子 → 子代成长”整条链。

## 1. 导入哪个包

**1.21.100 用这个：**

```
dist/MinePreggo_26.1108.22_1.21.100.mcaddon
```

其他版本：

```
dist/MinePreggo_26.1108.22_1.21.80-1.26.20.mcaddon   # 1.21.80–1.26.20
dist/MinePreggo_26.1108.22_1.26.30-1.26.60.mcaddon   # 1.26.30–1.26.60
```

手机端可以用同名的 `_Mobile` 包，内容与 PC 版一致。

- 同一个世界只装一套 BP/RP；换版本前删除旧包并升版本号，避免缓存。
- 脚本模块需要 Beta APIs（低版本目标尤其需要）；如果脚本没加载，先在实验开关里打开 Beta APIs。

## 2. 第一次进入

1. 进入游戏会自动弹出性别选择（`女性` / `男性`）。未选择前每 2 秒补弹一次，客户端仍在加载或表单被其他 UI 占用时会自动重试；`/reload` 后也会给在线但未选性别的玩家补弹。加载界面阶段被客户端丢弃的弹窗不会误判为“已选择”，只有真正的关闭操作才按原始逻辑默认男性。
2. 选女性才能怀孕；男性也能互动，但不会受孕。
3. 选完性别后会弹出皮肤类型：默认（玩家皮肤） / 预设（女性 Alex / 男性 Steve）；也可随时运行 /scriptevent minepreggo:skin。
4. 选完后会获得：
   - `minepreggo:interaction_wand`（互动道具）
   - `minepreggo:zombie_girl_spawn_egg` ×2
4. 模型显示由服务器 `playAnimation` 广播到所有客户端；重生、换维度、重进和每 2 tick都会重发当前性别/胸部/妊娠阶段，不依赖 `query.scoreboard`。如果没弹窗，手动执行：

```
/scriptevent minepreggo:gender female
/scriptevent minepreggo:give
```

## 3. 生成僵尸娘

任选其一：

- 用生成蛋右键地面。
- 或执行：

```
/scriptevent minepreggo:spawn
```

僵尸娘是中立生物，不会主动攻击。

## 4. 互动

1. 手持 `interaction_wand`，瞄准 8 格内的僵尸娘，右键。
2. 选择“开始互动”。
3. 每轮表单会显示：
   - 阶段（前戏 / 节奏 / 深入 / 峰值）
   - 兴奋、情绪、体力
   - **提示：这次要「慢一点 / 保持节奏 / 快一点」**
4. 在 **15 秒内**选择与提示一致的动作：
   - 正确：兴奋与情绪上升，连击增加；
   - 错误/超时：情绪与体力下降；
   - 情绪或体力归零会提前结束。
5. 峰值阶段结束会判定受孕（首版测试为 100%）。
6. 互动结束有 60 秒冷却。

## 5. 妊娠与产子

- 受孕后 actionbar 会显示 `妊娠 Pn  xx%`。
- 默认妊娠 **3 分钟**（测试用，正式版再调）。
- 想快速测试：

```
/scriptevent minepreggo:stage 8
/scriptevent minepreggo:birth
```

- 分娩会在玩家周围直接生成 1–3 个 `minepreggo:zombie_girl_baby`。
- 宝宝在 **30 个游戏日**后自动成长为成年僵尸娘（约 10 小时现实时间；睡觉/时间流逝会推进）。
- 测试时不想等，执行：

```
/scriptevent minepreggo:grow
```

- 不会产出任何物品胎儿或蛋。

## 5.5 玩家外观

- 选女性：
  - 默认皮肤：`geometry.minepreggo.female_default`（slim）+ `female_body_default`（`bP.a`/`bN`），使用玩家自己的皮肤。
  - 预设皮肤：`geometry.minepreggo.female_predefined`（slim）+ `female_body_predefined`（`bP.b`/`bQ`），使用 Alex extra 贴图。
  - 预设裸体：`female_predefined_naked` + `female_body_predefined_naked`，使用 Alex naked / `alex_extra_naked`。
- 选男性：
  - 默认皮肤：`geometry.minepreggo.male_default`（classic），使用玩家自己的皮肤，无女性身体层。
  - 预设皮肤：`geometry.minepreggo.male_predefined`（classic），使用 Steve，无女性身体层。
  - 预设裸体：`male_predefined_naked`，使用 Steve naked。
- 胸部 scale：

```
/scriptevent minepreggo:chest 1.0
```

  范围 0.8–1.3，默认 1.0；对应原版 `kF` 滑条。
- 预定义皮肤穿衣/裸体：

```
/scriptevent minepreggo:clothing dressed
/scriptevent minepreggo:clothing naked
```

- 怀孕 P0–P9 显示对应的 `belly_pN_default` / `belly_pN_predefined` / `belly_pN_predefined_naked`（`bO` / `bR` 完整阶段身体：腿/胸/肚子/臀部），未怀孕时全部隐藏并显示 `female_body_*`。
- 默认模式的身体层与阶段层使用玩家皮肤（`Texture.default`）；预定义模式使用 `alex_extra` / `alex_pN_extra`，裸体模式使用 `alex_extra_naked` / `alex_pN_extra_naked`。
- 基础模型固定为女性 slim、男性 classic；这是 Bedrock 服务端无法读取玩家皮肤模型类型的限制。
- 分层模型可能和护甲、披风、第一人称手臂穿插；后续单独处理。
- 分层模型可能和护甲、披风、第一人称手臂穿插；后续单独处理。

## 6. 调试命令

| 命令 | 作用 |
|---|---|
| `/scriptevent minepreggo:help` | 命令列表 |
| `/scriptevent minepreggo:gender female` | 设为女性 |
| `/scriptevent minepreggo:gender male` | 设为男性 |
| `/scriptevent minepreggo:skin` | 打开皮肤类型选择（默认/预设） |
| `/scriptevent minepreggo:spawn` | 面前生成僵尸娘 |
| `/scriptevent minepreggo:give` | 发互动道具 + 生成蛋 |
| `/scriptevent minepreggo:sex` | 与最近僵尸娘开始互动 |
| `/scriptevent minepreggo:pregnant` | 直接受孕（测试） |
| `/scriptevent minepreggo:chest 1.0` | 女性胸部 scale 0.8–1.3 |
| `/scriptevent minepreggo:clothing naked` | 预定义皮肤切裸体贴图 |
| `/scriptevent minepreggo:stage 5` | 把妊娠推进到 P5 |
| `/scriptevent minepreggo:birth` | 强制分娩 |
| `/scriptevent minepreggo:grow` | 强制所有幼体成年 |
| `/scriptevent minepreggo:clear` | 清除妊娠 |
| `/scriptevent minepreggo:status` | 查看性别/关系/妊娠 |
| `/scriptevent minepreggo:zombie_stage 5` | 最近僵尸娘切到 P5（并设为怀孕态） |
| `/scriptevent minepreggo:zombie_naked true` | 最近僵尸娘使用裸体贴图 |
| `/scriptevent minepreggo:zombie_form ill` | 最近僵尸娘切到 ill 贴图 |
| `/scriptevent minepreggo:zombie_expression 6` | 最近僵尸娘切表情覆盖层（0–19） |
| `/scriptevent minepreggo:zombie_reset` | 僵尸娘恢复基础未怀孕形态 |

## 7. 首版已知限制

- 玩家没有自定义性交动画；目前是僵尸娘播放 NoN 的 `playermplayer` 动作 + 表单互动。
- 玩家外观严格按 Minepreggo 原始 `lg_0`：`DEFAULT`（玩家皮肤）与 `PREDEFINED`（女性 Alex / 男性 Steve），`minepreggo:skin` 0/1。
- 宝宝使用成年僵尸娘皮肤缩小，不是独立婴儿模型。
- 幼体成长按世界天数计算；调试可用 `/scriptevent minepreggo:grow` 跳过 30 天。
- 只有 `zombie_girl` 一条物种线。
- 没有保护/生育力/液体/脏污/关系对话；这些是后续里程碑。
- 互动是表单轮次（带 15 秒限时），不是锁定快捷栏实时输入；后续会替换成道具输入。
- 没有 taming / 跟随 / 交易；僵尸娘是中立生物。
- 子代成年后可以互动；首版没有直系亲属限制。

## 8. 排查

如果出现以下情况：

| 现象 | 先检查 |
|---|---|
| 脚本没加载 | Beta APIs 是否开启；Content Log 是否有 `@minecraft/server` 错误 |
| 僵尸娘隐形/紫黑 | `resource_pack/entity/zombie_girl.entity.json` 的 geometry/texture 路径 |
| 生成蛋没图标 | `resource_pack/textures/item_texture.json` 与 `textures/items/minepreggo/*` |
| 互动道具没反应 | 是否瞄准 8 格内僵尸娘；`/scriptevent minepreggo:sex` 兜底 |
| 妊娠不推进 | `/scriptevent minepreggo:status`；确认性别为女性 |
| 分娩没生成 | 周围是否有空间；看内容日志是否有 `spawnEntity` 错误 |
| 两个玩家模型重叠 | 性别动画没生效；看 `appearance.js` / `playAnimation` 日志 |
| 胸部/孕肚不显示 | 确认女性且已怀孕；`/scriptevent minepreggo:chest 1.0`；看 `female_body` / `belly_pN` 的 geometry 与动画日志 |
| 预设皮肤不显示 Alex/Steve | 确认 minepreggo:skin 为 1；检查 steve / lex / lex_extra / lex_pN_extra 贴图路径是否被覆盖 |
| `minecraft:icon -> texture ... not present in the Schema` | 物品 JSON 的 icon 用字符串形式或 `textures.default`，不要用旧的 `texture` 字段 |
| `child 'animation_controllers' not valid here` | 控制器要写进 client entity 的 `animations` 映射，由 `scripts.animate` 引用；`description` 下没有 `animation_controllers` |
| `locator lead_hold ... doesn't exactly match` | male/female 两套 geometry 同时渲染，`lead_hold` 必须完全一致；当前统一为 `[-6,15,1]` |

把 Content Log 里 `[minepreggo]` 开头的行发回来即可定位。
