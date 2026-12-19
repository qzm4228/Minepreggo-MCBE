# Minepreggo [Bedrock]

把 Java 版 **Minepreggo 1.3.6**（Forge 1.20.1，作者 DixMK）移植为基岩版附加包。

- 命名空间：`minepreggo`
- 包：`MinePreggo_BP` + `MinePreggo_RP`
- 目标引擎：`1.21.80 - 1.26.60`（两段，见 `config/targets.json`）
- 工程结构、生产线与移植阶段：见 [`docs/minepreggo-port.md`](docs/minepreggo-port.md)
- 内容计划（Minepreggo 性别/妊娠内核 + NoN 可交互性交系统）：见 [`docs/content-plan.md`](docs/content-plan.md)
- 第一条可玩线的实机测试步骤：见 [`docs/test-guide.md`](docs/test-guide.md)
- 玩家外观：严格按 `lg_0` 的 `DEFAULT` / `PREDEFINED`，女性 `bP.a/bN/bO` 或 `bP.b/bQ/bR`；见 [`docs/player-appearance.md`](docs/player-appearance.md)
- 僵尸少女模型/纹理：基础 + P0–P9 + 裸体 + ill + 19 表情；见 [`docs/zombie-girl.md`](docs/zombie-girl.md)
- 原始模组深度笔记：状态机、生育力、妊娠阶段、实体族、NoN 边界；见 [`docs/original-minepreggo-deep-dive.md`](docs/original-minepreggo-deep-dive.md)

## 一条命令

```powershell
python tools_py/pipeline.py
```

流程：`extract_jar → generate → build_config → validate_build`，产物在 `dist/`：

```
dist/MinePreggo_<版本>_<目标>.mcaddon          # PC
dist/MinePreggo_<版本>_<目标>_Mobile.mcaddon   # Mobile
```

## 目录

| 路径 | 用途 |
|---|---|
| `behavior_pack/` | 行为包（manifest、脚本、物品/方块/实体/配方/刷怪、语言） |
| `resource_pack/` | 资源包（贴图、音效、模型、动画、UI、语言） |
| `config/project.json` | 项目元数据（命名空间、包名、平台、jar 路径） |
| `config/packs.json` | 包定义（uuid、显示名、依赖） |
| `config/targets.json` | 引擎/脚本模块版本目标 |
| `config/version.json` | **唯一的版本号来源** |
| `tools_py/` | Python 生产线 |
| `docs/` | 移植文档（`agent开发.md` 为继承的硬性约定参考） |
| `jar/` | 6 个 Java 文件 + `needsofnature/` 内容包（不打包）；清单见 [`docs/jar-mod-survey.md`](docs/jar-mod-survey.md) |

## 当前状态

- [x] BP/RP 骨架、manifest、脚本入口
- [x] 版本/目标/包配置改为 Minepreggo
- [x] 生产线：jar 解包 → 资产导入（贴图/音效/语言）→ 多目标打包 → 静态校验
- [x] `dist/` 产出 4 个可导入的 `.mcaddon`，校验 0 error
- [x] **第一条可玩线**：性别 → 僵尸娘互动 → 受孕 → P0–P9 → direct 产子 → 子代成长
- [x] 从 NoNpack 导入 player 骨架、基础 skin、`playermplayer` 动画
- [x] 交互道具、僵尸娘生成蛋、调试命令、测试指南
- [x] 玩家外观严格按 Minepreggo `DEFAULT` / `PREDEFINED`：玩家皮肤、女性 Alex、男性 Steve；补齐预定义 naked、`bP.a/bN/bO` / `bP.b/bQ/bR` 三层、0.8–1.3 胸部 scale 和 6/3/30 套动画层。
- [x] 僵尸少女完整模型/纹理：基础 + P0–P9 + 裸体 + ill + 19 表情；43 张 128×128 贴图、12 个成人 + 1 个 baby 渲染控制器、服务端 playAnimation 控制阶段。
- [ ] 护甲与第一人称适配（玩家皮肤已直接使用，附加层可能穿模）
- [ ] 方块 / 物品 / 配方 / 掉落表（全量）
- [ ] 其余物种与逐阶段胸部/臀部外观
- [ ] 60+ 自定义效果
- [ ] GUI（玩家设置、产检、PreggoMob 背包/交易）
- [ ] 结构（scientific_illager_hideout）

## 来源与授权

`jar/minepreggo-official-1.3.6-mc1.20.1.jar` 为 **All Rights Reserved**。对外分发前需取得作者授权；工程内的 `docs/`、`agent开发.md` 继承自 Advoreture/PCraftRevorn，仅作移植方法参考。
