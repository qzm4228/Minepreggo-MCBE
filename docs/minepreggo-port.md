# Minepreggo → Bedrock 移植工程

> 源模组：**Minepreggo 1.3.6**（Forge 47 / MC 1.20.1，作者 DixMK，All Rights Reserved）
> 目标：**Bedrock 1.21.80 – 1.26.60**（BP + RP + ScriptAPI 2.x）
> 命名空间：`minepreggo`

本文件是当前工程的**结构与生产线说明**，以及移植阶段表。逐功能的 Java→Bedrock
映射在内容开始落地后补充到 `docs/file-mapping.md`（该文件目前仍是 PCraftRevorn 的）。

---

## 1. 工程结构

```
minepreggo/
├─ behavior_pack/                 MinePreggo_BP（唯一的脚本入口）
│  ├─ manifest.json
│  ├─ scripts/
│  │  ├─ main.js                  import "./minepreggo/bootstrap.js"
│  │  └─ minepreggo/bootstrap.js
│  ├─ blocks/ entities/ items/ recipes/ loot_tables/ spawn_rules/
│  └─ texts/                      build 时注入 pack.name / pack.description
├─ resource_pack/                 MinePreggo_RP
│  ├─ manifest.json
│  ├─ entity/ models/ animations/ animation_controllers/ render_controllers/
│  ├─ particles/ sounds/ texts/ textures/ ui/
│  └─ ui/_ui_defs.json
├─ config/
│  ├─ project.json                命名空间、bundle 前缀、平台、jar/source 路径
│  ├─ packs.json                  包 uuid / 显示名 / 依赖
│  ├─ targets.json                2 段引擎 × 脚本模块版本
│  └─ version.json                唯一版本号
├─ tools_py/
│  ├─ pipeline.py                 总控
│  ├─ extract_jar.py              jar → .work/mod
│  ├─ generate.py                 骨架 + 资产基线（贴图/音效/语言）
│  ├─ build_config.py             按 config 生成 manifest 并打包
│  ├─ dist_resolver.py            dist.json 分版本文件
│  ├─ validate_build.py           产物静态校验
│  └─ generate_*.py 等            PCraftRevorn 遗留生成器（仅参考，不参与流程）
├─ docs/
└─ jar/minepreggo-official-1.3.6-mc1.20.1.jar
```

`behavior_pack/` 与 `resource_pack/` 是**手写源码树**：`generate.py` 不会清空它们，只重建
`textures/<kind>/minepreggo/`、`sounds/minepreggo/`、`texts/*.lang` 这些生成物。

## 2. 生产线

```powershell
python tools_py/pipeline.py                 # 用 config/version.json 构建
python tools_py/pipeline.py 26.1108.0       # 先改版本，再构建
```

| 步骤 | 作用 |
|---|---|
| `extract_jar.py` | 把 `config/project.json.source_jar` 解到 `.work/mod`；已解包则跳过（`--force` 重解） |
| `generate.py` | 确保目录；把 `assets/minepreggo/{lang,textures,sounds}` 导入 RP，生成 `sound_definitions.json` 与 `texts/*.lang`；复制 `logo.png` 为 `pack_icon.png` |
| `build_config.py` | 用 `config/packs.json` + `targets.json` 重写 manifest、注入语言、按 `dist.json` 选变体、打包 |
| `validate_build.py` | JSON 可解析、脚本入口存在、包依赖版本一致、`_ui_defs` / 音效引用存在 |

产物：

```
dist/MinePreggo_<版本>_<目标>.mcaddon
dist/MinePreggo_<版本>_<目标>_Mobile.mcaddon
```

- PC 文件名无后缀，Mobile 带 `_Mobile`；
- `config/project.json.platforms` 控制默认构建哪些平台；
- 平台专属文件用 `platform_overrides`（键为 `<base_dir>/<相对路径>`）替换，不再写死。

### 分版本文件

沿用 Advoreture 的 `dist.json`：某个文件在特定引擎区间需要不同内容时，在该目录放：

```json
{
  "ui/example.json": { "1.26.x": "example.1.26.json" }
}
```

未命中的版本使用原文件；变体源文件本身不单独打包。

## 3. 当前已完成

- BP/RP 骨架、manifest、脚本入口、`_ui_defs.json`
- `config/*` 已从 PCraftRevorn 切换为 Minepreggo（`packs.json` 重写、新增 `project.json`）
- 生产线可一条命令跑通；4 个 `.mcaddon` 校验 0 error
- 资产基线：519 张贴图、21 个音效、6 种语言、`sound_definitions.json`

## 4. 移植阶段（建议）

| 阶段 | 内容 | 关键风险 |
|---|---|---|
| P0 | 骨架 / 生产线 / 校验 | ✅ 已完成 |
| P1 | 方块 4、物品（食物、标本、护甲、Banner Pattern）、122 配方、13 掉落表 | Java 物品模型→Bedrock icon；配方直转 |
| P2 | 生物：zombie_girl / creeper_girl / ender_woman / slime_girl 的 hostile + tamable 与 P0–P9 阶段；scientific_illager / reproduction_witch | 变体数量大 → `minepreggo:stage` 实体属性 + render controller；贴图命名规则需从资产归纳 |
| P3 | 妊娠状态机（受孕/阶段/分娩/流产/晨吐/哺乳）；产子走 NoN 的 `direct` 幼年实体，不用物品胎儿/蛋 | 60+ 自定义效果不可注册 → 脚本伪效果 + actionbar；玩家状态用 dynamic property |
| P4 | 玩家外观（性别、胸部尺寸）与腹部渲染 | 参考 `gender_pack` 的做法：RP 拥有 `minecraft:player`，状态驱动贴图；无自定义模型 |
| P5 | GUI：玩家设置、产检、PreggoMob 主界面/背包/交易、科学村民服务、请求菜单 | 6 个容器 GUI → `ActionFormData` / `ModalFormData` |
| P6 | 结构 `scientific_illager_hideout` + 9 个 biome modifier | `.nbt` → `.mcstructure` 或脚本放置；刷怪改 `spawn_rules` |
| P7 | 进度（45）、Banner、音效/字幕、平衡 | 进度可直转；字幕键需映射 |

## 5. Java → Bedrock 对照（本模组）

| Java | Bedrock 方案 |
|---|---|
| `dev.dixmk.minepreggo.*`（混淆类，2060 个） | 逻辑需按资产/数据与运行时行为逆推；不能逐类对照 |
| Mixin（`mixins.minepreggo.json`） | 不可移植；对应效果改用脚本事件/组件 |
| 60+ `MobEffect` | 脚本伪效果（标记 + 原版效果 + actionbar） |
| 6 种 `damage_type` | 脚本伤害 + 自定义死亡消息近似 |
| 自定义 GUI（`textures/gui/*`） | `@minecraft/server-ui` 表单 |
| 玩家性别/胸部/孕妇模型 | RP 覆盖 `minecraft:player` + 状态属性/记分板驱动 |
| 后处理 shader（模糊/去饱和） | 不可移植 |
| `.nbt` 结构 + jigsaw | `.mcstructure` 或脚本方块放置 |
| 11 个 `forge/biome_modifier` | `spawn_rules.json` |
| 122 配方 / 13 掉落表 / 45 进度 | 可转换 |

## 6. 待确认

0. **内容方向**：Minepreggo 提供性别/妊娠内核，NeedsOfNature 提供可交互性交系统；
   完整设计见 [`content-plan.md`](./content-plan.md)。
   `jar/` 里的 `needsofnature` 1.5.3（Fabric 1.21.11，非商业许可）与旧版工具不属于本生产线；
   盘点见 [`jar-mod-survey.md`](./jar-mod-survey.md)。
1. **授权**：源模组 All Rights Reserved，需作者同意后才能公开分发资产与代码。
2. **混淆类**：是否能在获得授权后拿到可读源码；否则 P3/P5 的行为细节只能靠实机观察。
3. **玩家外观**：出生/换肤同步、联机可见性，需要先做最小验证。
4. **语言**：Java 的 `en_us.json` 键已按规则映射；GUI 文案键保留原样，等 UI 落地时再分配。
