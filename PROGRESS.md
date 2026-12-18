# 《棕色尘埃2》战斗研究 — 现有进度总览（供 Grok Build 查询）

- 整理时间：2026-12-18 16:48（北京时间，UTC+8）
- 项目：专属战斗研究与排轴助手（项目说明见 `research/project-brief.md`，分工见 `research/TEAM.md`）
- 目标仓库：https://github.com/cchaoran2-sketch/BD2 （`main` 分支）
- 本文件是入口。下文路径均为**仓库内相对路径**；文中出现的 `/workspace/bd2/...` 是整理时的本地来源路径，只用于说明出处，仓库里以相对路径为准。

---

## 1. 一句话状态

阶段 01–04 和阶段 06 骨架已有交付物；阶段 01 的 8 项争议用户已裁定，阶段 02 的 T1/T2/T3/T4/T7/T8、阶段 03 的若干缺口、阶段 04 的 G01–G06 仍待用户游戏内实测裁定；阶段 05、07、08、09 尚未开始。角色数据和装备数据已同步到仓库 `data/`。

## 2. 仓库中已同步的数据文件

| 仓库路径 | 大小（字节） | 版本 | 内容 | 提交 |
|---|---|---|---|---|
| `data/heroes_data.json` | 3,385,943 | v2026.12.17 | 角色数据库：88 角色、194 服装、4 召唤物 | c4c3ed3（2026-12-18） |
| `data/equipment_data.json` | 1,338,521 | v2026.12.18 | 装备数据库：223 件（专属装备 88、制作装备 60、魔兽/活动装备 75），含 1,797 个游戏装备 ID 变体 | 1358605（2026-12-18，当前 main 最新提交） |
| `README.md` | — | — | 内容只有 `# BD2` | — |

- `data/heroes_data.json` 基于本地 `stage03/characters.json`，只额外写入了 `meta.data_version = "v2026.12.17"` 和 `meta.pushed_date = "2026-12-18"` 两个字段，其余内容完全一致（本次已逐键比对确认，差异仅在 `meta`）。**角色数据以 `data/heroes_data.json` 为准。** 本目录 `research/stage03/characters.json` 是本地原版（3,385,875 字节，没有这两个 meta 字段）。
- `data/equipment_data.json` 与本地 `stage03/equipment.json` 逐字节一致（SHA-256 相同）。为避免重复，本目录**没有**再复制 `equipment.json`，请直接查 `data/equipment_data.json`。
- 字段说明：角色库见 `research/stage03/schema.md`；装备库字段以 `data/equipment_data.json` 内的结构与 `meta.notes` 为准。

## 3. 各阶段完成情况

| 阶段 | 内容 | 状态（依据 TEAM.md 截至 2026-12-17 及各阶段报告） | 主要文件 |
|---|---|---|---|
| 01 基础调研 | 战斗机制知识库 | 已完成；用户已裁定全部 8 项争议。知识库 97 条规则（已验证 69、社区推导 20、用户确认 8）。阶段报告写的是初版 95 条，之后因用户确认补充。 | `research/stage01/` |
| 02 数值研究 | 伤害公式与结算顺序 | 主体伤害公式通过审核；T1、T2、T3、T4、T7、T8 待用户实测裁定；T5/T6 已按阶段 01 用户确认口径固定。 | `research/stage02/` |
| 03 角色研究 | 结构化角色数据库 | 已提交初版；2026-12-17 回填斐杰「禁忌圣诞」并同步同批 8 套服装变动（88 角色、194 服装、4 召唤物、占位 0）。按 TEAM.md 仍在等待用户确认阶段 03。 | `research/stage03/`、`data/heroes_data.json` |
| 03 附属 装备数据 | 装备数据库 | 2026-12-18 按用户要求整理并推送；88/88 专武与角色库对齐。公开来源未提供的字段记为 null。 | `data/equipment_data.json` |
| 04 玩法研究 | 魔兽追踪、公会战两套独立模型 | 已完成并自检通过（`validate_stage04.py`），提交审核，等待用户确认后再进入阶段 05。 | `research/stage04/` |
| 05 历史验证 | 复现历史高分排轴 | 未开始（本地无 stage05 目录），等待前置阶段确认。 | — |
| 06 工具搭建 | 模拟器、校验器、求解器 | 核心骨架完成，27 项单元测试通过；争议项做成可切换的 `RuleConfig` 参数；魔兽/公会战适配器（`GameplayAdapter`）仍是骨架，等待阶段 04 审核与实测结论落地后接入。 | `research/stage06/` |
| 07 账号适配 | 个人账号数据库 | 未开始（本地无 stage07 目录）。 | — |
| 08 正式应用 | 当期 BOSS 排轴 | 未开始（本地无 stage08 目录）。 | — |
| 09 持续优化 | 版本与实战反馈迭代 | 未开始（本地无 stage09 目录）。 | — |

项目规则（TEAM.md）：每次只推进经用户确认启动的阶段；未经用户确认不修改阶段 01/02 已核定文件及原始快照；未裁定项用显式开关，不把推测当定论；魔兽追踪与公会战模型严格分离。

## 4. 用户已确认的规则（阶段 01）

知识库中状态为「用户确认」的 8 条：

| 规则 | 结论 |
|---|---|
| R04 | 敌方回合前不能调整站位 |
| R41 | 本回合内回复的 SP 不能在同一回合使用，下一回合才可用 |
| R45 | SP 超过上限的部分会丢失 |
| R57 | 先发制人发动后该服装进入冷却，第 1 回合不能再用 |
| R63 | 魔兽追踪与工会战中，弱点部位连锁 **大于 3** 后必定致命，并对所有部位生效（T5） |
| R81 | 技能内效果顺序以官方为准：有益效果先于有害效果 |
| R96 | 工会战 BOSS 技能会显示随机还是触发，不按「全固定」或「全随机」一概而论 |
| R97 | 魔兽追踪换队后 BOSS 技能循环不会重置 |

另：T6「不同服装的同类增益可叠加」在阶段 03 报告、TEAM.md 和阶段 06 `RuleConfig` 中均记为用户确认（知识库中没有单独标为「用户确认」的对应条目）。阶段 06 已把以上结论固化为默认值。

## 5. 待实测 / 待确认事项

测试方法见 `research/ingame-test/待确认事项与测试方案.md`（2026-12-18，含回传记录表）。截至整理时，本地文件中**没有**记录这些测试的结果或裁定。

### 5.1 阶段 02 伤害争议
| 编号 | 议题 |
|---|---|
| T1 | 水火风默认属性抵抗 50%（Ludens）还是 25%（GameKee） |
| T2 | 逐步取整：BotAn 前两步向下取整，还是 GameKee 每步抹零 |
| T3 | 固定伤害能否被能量防卫抵挡 |
| T4 | 持续伤害是否吃当前连锁加伤 |
| T7 | 消耗伤害（Consumed）完整乘区 |
| T8 | 第三方计算器绝对倍率与图鉴文案不符（以游戏内说明为准复算） |

### 5.2 阶段 03 角色数据缺口
- C1 帕莱特「奇迹紫罗兰」、C2 马莫尼勒「死亡之夜」（测试方案中写作「玄夜」）：Mira 与 BD2DB 的 SP 不一致，尚未解释；库内采用 BD2DB。
- C3 露比雅「海洋女帝」、C4 莱维亚「过热」：疑似 2026-12-03 平衡造成的版本差；库内采用 BD2DB。
- Mira 范围图案为社区推导，需抽检 5–10 套；鲁「白色猫咪」爆发 1 阶后的范围也是推定。
- 3 个自爆召唤物（崇拜假面、诽谤假面、兔女郎之魂）没有 SP/CD，是否耗队伍 SP、是否占行动待确认。
- 斐杰「禁忌圣诞」：「夺取持续伤害」是否移除敌人身上的持续伤害；基础与潜能后范围待截图确认。
- 部分 `damage.hit_count` 为符号值，`hit_count_chain` 与 `damage.hit_count` 偶有不一致，以技能文本为准。
- 可选：R43 备注中「SP 消耗减少是否在施放当回合生效」未核实。

### 5.3 阶段 04 玩法缺口
| 编号 | 议题 |
|---|---|
| G01 | 公会战开场 SP / 每回合回复（社区有 15/5、16/6 等说法） |
| G02 | 魔兽追踪换队后 SP：重置为开场值还是继承剩余 |
| G03 | 公会战 Break 后 BOSS 技能队列：顺延还是取消 |
| G04 | 兰斯洛特充能来源 |
| G05 | 兰斯洛特出场首回合技能：强制释放还是可自选 |
| G06 | 2026 是否仍有侵略防御战前置阶段 |

较低优先级：G07 多部位是否共享总血量、G08 跨队 DoT 面板快照、G09 反击按头部结算例外、G10 公会 Overkill 取前 N、G11 结算绝对时刻；资料补全缺口见 `research/stage04/gaps.md`。

### 5.4 装备数据缺失（`data/equipment_data.json` 的 `meta.notes`）
强化 +0~+9 逐级主属性成长表、专属装备 R 等级的专属固定属性、制作材料 Ancient Crystal 的中文名、魔兽装备「廢料裝甲」的游戏装备 ID，以及 3 件 Miraheze 尚未收录的魔兽装备（逆轉項鍊、螺旋破壞者、珍貴回憶）的活动来源，均为 null，未编造。

### 5.5 待用户审核
- 阶段 03 整体是否通过。
- 阶段 04 两套模型的隔离边界与差异表、gaps 处理方式、阶段 02 开关默认值是否可接受、是否批准进入阶段 05。

## 6. 定时同步任务

已有例行任务「每周四同步 BD2 游戏数据到 GitHub」，每周四北京时间 23:00 左右运行，**只允许更新 `data/heroes_data.json`**；`data/equipment_data.json` 不在其范围内。用户已表示剩余工作将移交 Grok Build。

## 7. 文件索引

### 7.1 项目说明
| 路径 | 说明 |
|---|---|
| `research/project-brief.md` | 用户长期项目说明，阶段 01–09 定义 |
| `research/TEAM.md` | 团队分工、协作硬规则、截至 2026-12-17 的进度 |

### 7.2 阶段 01
| 路径 | 说明 |
|---|---|
| `research/stage01/knowledge-base.md` / `.json` | 战斗机制知识库（97 条规则，含来源与用户确认记录） |
| `research/stage01/stage01-report.md` | 阶段 01 审核报告 |

### 7.3 阶段 02
| 路径 | 说明 |
|---|---|
| `research/stage02/damage-model.md` / `.json` | 伤害模型、乘区、结算顺序、取整、特殊伤害 |
| `research/stage02/validation-samples.md` | 验证样例 |
| `research/stage02/calc_samples.py` | 样例计算脚本 |
| `research/stage02/stage02-report.md` | 阶段 02 审核报告（T1–T8 列表） |

### 7.4 阶段 03
| 路径 | 说明 |
|---|---|
| `research/stage03/characters.json` | 本地角色库原版（与 `data/heroes_data.json` 仅差两个 meta 字段） |
| `research/stage03/characters.csv` | 扁平可读版（194 行服装） |
| `research/stage03/characters-overview.md` | 角色/服装中文一览与配合标签统计 |
| `research/stage03/cooperation.json` | 配合标签汇总 |
| `research/stage03/schema.md` | 字段说明与阶段 01/02 对接 |
| `research/stage03/sources.md` | 来源清单 |
| `research/stage03/gaps.md` | 缺口、冲突、待验证项 |
| `research/stage03/stage03-report.md` | 阶段 03 审核报告及 2026-12-17 更新记录 |
| `research/stage03/_build_db.py`、`_build_stats.json`、`_update_dominant_santa.py`、`_sync_bd2db_20261217.py` | 本地构建/更新脚本与构建统计。脚本写死 `/workspace/bd2/...` 路径并依赖未上传的原始抓取缓存，仅供了解构建过程，不要直接运行 |
| （未复制）`stage03/equipment.json` | 与 `data/equipment_data.json` 相同，见第 2 节 |

### 7.5 阶段 04
| 路径 | 说明 |
|---|---|
| `research/stage04/fiend-hunter-model.json` / `.md` | 魔兽追踪玩法模型 |
| `research/stage04/guild-raid-model.json` / `.md` | 公会战玩法模型 |
| `research/stage04/schema.json` / `.md` | 统一 Schema 与隔离约定、对接指南 |
| `research/stage04/sources.md` | 来源清单 |
| `research/stage04/gaps.md` | G01–G11 缺口与推荐默认 |
| `research/stage04/stage04-report.md` | 阶段 04 审核报告 |
| `research/stage04/validate_stage04.py` | 结构与隔离自检脚本（按脚本所在目录定位文件） |

### 7.6 阶段 06
| 路径 | 说明 |
|---|---|
| `research/stage06/README.md` | 目录、运行方式、`RuleConfig` 一览 |
| `research/stage06/interface-spec.md` | 跨阶段接口规范 |
| `research/stage06/bd2_sim/` | Python 包：config、models、loader、damage、range_util、gameplay、simulator、validator、solver |
| `research/stage06/tests/` | unittest 测试（27 项） |
| `research/stage06/examples/` | 伤害样例、多回合演示、求解演示 |

### 7.7 实测与原始快照
| 路径 | 说明 |
|---|---|
| `research/ingame-test/待确认事项与测试方案.md` | 待确认事项与测试方案（测试 1–11 及可选 R43），回传记录表 |
| `research/snapshots/character-skills.json` / `.csv` | **原始快照**（2026-12-16，88 角色、193 服装、4 召唤物），已被阶段 03 角色库取代，仅供追溯 |
| `research/snapshots/combat-logic.md` | **原始快照**：早期战斗逻辑参考（2026-12-16），已被阶段 01 知识库取代，仅供追溯 |

## 8. 运行与校验说明（2026-12-18 实测）

- 本目录全部 9 个 JSON 可正常解析；2 个 CSV 可读；全部 22 个 Python 文件语法可编译。
- `stage04/validate_stage04.py`：在本目录副本中运行，ALL CHECKS PASSED。
- `stage02/calc_samples.py`：在本目录副本中运行成功，输出与本地原版一致。
- 阶段 06 测试：在本机运行 `PYTHONPATH=<stage06 目录> python3 -m unittest discover -s tests -v` 通过 27/27，三个示例脚本均正常退出。
- **路径依赖**：`stage06/bd2_sim/loader.py` 默认读取 `/workspace/bd2/stage03/characters.json`，`tests/test_loader.py` 也写死了这一路径。上面的通过结果是因为整理机器上仍存在 `/workspace/bd2/`。在隐藏 `/workspace/bd2` 的隔离环境中重跑副本时，27 项中有 4 个测试类在 setUpClass 报 `FileNotFoundError: /workspace/bd2/stage03/characters.json`，`run_multiturn_demo.py`、`run_solver_demo.py` 同样失败，`run_damage_samples.py` 不受影响。在其他环境使用时，需要把仓库的 `research/` 放到 `/workspace/bd2/`（即 `/workspace/bd2/stage03/characters.json` 等），或修改/显式传入数据路径（本次未改代码）。`data/heroes_data.json` 与 `research/stage03/characters.json` 内容等价，也可作为加载来源。
- 运行测试时请加 `PYTHONDONTWRITEBYTECODE=1`，避免生成 `__pycache__`。

## 9. 未上传内容

以下本地内容体积较大或属于中间产物/备份，未包含在本目录中；来源清单见各阶段 sources 文件：
- `/workspace/bd2/wiki/`：早期原始抓取缓存（约 6.3 MB）
- `/workspace/bd2/src/`、`stage01/src/`、`stage02/src/`、`stage03/src/`、`stage04/src/`：各阶段来源存档
- `/workspace/bd2/equip_work/`：装备数据整理的中间文件与抓取缓存（约 26 MB）
- `stage03/_backup_20261216/`、`stage03/_backup_20261217_pre_sync/`、`ingame-test/_backup_20261216/`：修改前备份
- 各处 `__pycache__/`

## 10. 建议查询路径

1. 先读本文件，再读 `research/TEAM.md` 与 `research/project-brief.md` 了解分工与阶段定义。
2. 规则：`research/stage01/knowledge-base.md`；伤害：`research/stage02/damage-model.md`。
3. 角色数据：`data/heroes_data.json`（字段见 `research/stage03/schema.md`，缺口见 `research/stage03/gaps.md`）；装备：`data/equipment_data.json`。
4. 玩法：`research/stage04/`；工具：`research/stage06/README.md` 与 `interface-spec.md`。
5. 待裁定事项：`research/ingame-test/待确认事项与测试方案.md` 与各阶段 gaps 文件。
