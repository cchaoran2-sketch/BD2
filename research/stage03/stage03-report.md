# 阶段 03 审核报告：角色研究

日期：2026-12-16（Asia/Shanghai）  
状态：**提交审核，等待用户确认后再进入阶段 04**  
约束遵守：未修改阶段 01/02 已提交文件；未修改 `combat-logic.md`、`character-skills.json/csv`；成果均在 `/workspace/bd2/stage03/`。

## 1. 交付物路径

| 文件 | 说明 |
|---|---|
| `characters.json` | 结构化角色数据库（主交付） |
| `characters.csv` | 扁平行可读版 |
| `characters-overview.md` | 角色/服装中文一览 + 配合标签统计 |
| `cooperation.json` | 配合标签汇总（亦含于 JSON 顶层 cooperation） |
| `schema.md` | 字段说明与阶段 01/02 对接 |
| `sources.md` | 来源清单 |
| `gaps.md` | 缺口 / 冲突 / 待验证 |
| `stage03-report.md` | 本报告 |
| `src/` | 新来源归档 |

## 2. 覆盖范围

| 项 | 数量 |
|---|---|
| 角色 | **88** |
| 服装 | **194**（2026-12-17 起全部来自 BD2DB；Dominant Santa 已回填，stub 0） |
| 召唤物 | **4** |
| 有结构化 effects 的服装 | 193 |
| 有 Mira 范围图案的服装 | 193 |
| 有爆发数据的服装 | 见库内 `has_burst`（约 58+，以 JSON 为准） |

## 3. 相对旧数据（character-skills.json）补齐的字段

| 类别 | 补齐内容 |
|---|---|
| 角色面板 | `base_stats_max_level`、`engraving`、`awakening`、多语言名 |
| 范围 | `range.code` + **Mira 格子图案**（grid/cells/target_cell/多形态） |
| 强化 | 明确的 `levels[0..5]`（SP/CD/VALUEn），不默认只给满强 |
| 潜能 | 结构化 `skill_potential`（含 switches）+ `potential_tree` |
| 爆发 | 结构化 `burst`（阶、额外 SP、switches、多语言） |
| 效果对接 | `damage_type` 中文/阶段02引用；`modifier.damage_zone` 映射乘区；`scale_attr`；触发时点 |
| 养成附属 | `permanent_stats`、`bonding_stats`、`prestige`、`balance_history` |
| 配合 | `synergy_tags` / `cooperation.by_tag`（仅 effects 归纳） |
| 冲突透明 | `sp_conflict` 并列 Mira/BD2DB |
| 新服装占位 | ~~Valze Dominant Santa 空 stub~~ 2026-12-17 上线后已按 BD2DB 回填（见文末更新） |

## 4. 与阶段 01 / 02 的对接方式

- **阶段 01：** SP/CD、目标、段数、范围、触发时点、击退/召唤/挑衅等标签可直接喂回合模拟。用户已确认的 SP 同回合同用禁止、先发制人进冷却等，在排轴层遵守，不改阶段 01 文件。  
- **阶段 02：** `scale_attr` + 倍率 VALUE + `damage_type` + `modifier.damage_zone` → 套用阶段 02 乘区公式。阶段 02 争议项（T1/T2/T3/T4/T7/T8）**不在本阶段裁定**。  
- **T5/T6：** 按用户确认——弱点连锁 **>3** 后全部位必定致命；不同服装同类增益可叠加——供后续排轴使用，本库不改阶段 02 原文。

## 5. 仍缺与冲突（摘要）

- **冲突：** 奇迹紫罗兰、死亡之夜 SP（未解释）；海洋女帝、过热 SP（疑 12/3 平衡，本库跟 BD2DB）。  
- **空：** ~~Dominant Santa 技能~~ 已于 2026-12-17 回填。  
- **召唤物：** 3 自爆无 SP/CD。  
- **范围：** 坐标依赖 Mira 社区模板；code↔潜能图案未自动绑定。  
- **效果：** 以 BD2DB effects 为主，文本-only 机制可能漏。

## 6. 需要用户审核的要点

1. **C1/C2 SP** 是否指定以 BD2DB 或 Mira 为准，或等你实测后再定。  
2. **C3/C4** 是否确认“跟 BD2DB（12/3 后）”即可关闭冲突。  
3. ~~Dominant Santa stub 与空中文名处理是否接受~~ 已回填，中文名按 BD2DB 为「禁忌圣诞」。  
4. Mira 范围作为“社区推导”用于后续站位搜索，是否可接受；是否要求先抽检再进入阶段 04。  
5. 配合关系粒度是否够用（仅标签，无攻略式推荐）。  
6. 阶段 03 整体是否通过；通过后才进入阶段 04 玩法模型。

## 7. 本阶段明确未做

- 玩法模型（魔兽/公会战）  
- 战斗模拟器 / 排轴求解器  
- 当期 BOSS 排轴  
- 账号持有与装备数据  
- 修改已核定的阶段 01/02 文件  

---

请审核。确认后我再进入阶段 04。

## 8. 2026-12-17 更新：Dominant Santa 上线后回填

- 来源：BD2DB `db-characters` 包（2026-12-17 抓取，已收录 `Valze_2`）；神ゲー攻略、GameWith 同日页面交叉核对；Miraheze 该服装页仍无技能。详见 `sources.md` S15–S18。
- 服装：斐杰「禁忌圣诞」（繁中 聖誕主宰 / Dominant Santa / ドミナント・サンタ / 도미넌트 산타），技能「不许哭哦」（Better Not Cry），暗属性、魔法、5 星，目标最前方，1 段。
- SP +0→+5：4/3/3/3/3/3；CD：全 3。
- 倍率：直击魔法伤害 300/300/350/400/450/500%；出血（6 回合）200/200/225/250/275/300%。
- 效果：夺取敌人身上的持续伤害，每夺取 1 个给自身叠 1 层血气（6 回合，每层使自身持续伤害 +5%，最多 40 层）。
- 范围：基础 `dark_066`，3x3 十字 5 格；潜能 P3 改为 `dark_071`，5x5 共 10 格（社区推导）。
- 潜能：P1、P2 各出血伤害 +25%；P3 攻击范围扩大。爆发：1 阶出血 +75%（额外 SP 1）、2 阶出血 +75%（额外 SP 1）、3 阶伤害 +100%（额外 SP 1）。
- 常驻：魔法力 +5.20%；绑定：魔法力 +80、暗属性伤害 +45.60%。获取：服装抽取。
- `costume_id` 由 `Valze_Dominant_Santa_STUB` 改为 BD2DB 的 `Valze_2`。
- 统计：有结构化 effects 的服装 193 → 194；有范围图案的服装 193 → 194；stub 1 → 0。服装总数仍为 194，角色 88，召唤物 4。
- 仍待确认：范围格子为社区推导；「夺取持续伤害」是否移除敌人身上的持续伤害。
- 只改了 Dominant Santa 这一条服装记录和 meta 统计；其他服装、`cooperation.json`、阶段 01/02 文件均未改动。修改前的文件备份在 `stage03/_backup_20261216/`。

## 9. 2026-12-17 补充：同步 BD2DB 新包中的其他服装变动

用户确认「这次服装变动一并加进去」后，把 2026-12-17 BD2DB 新包相对 2026-12-16 旧包的其他变动同步进库。完整差异清单见 `sources.md` 的「补充」一节。

| 服装 | 库内改动 |
|---|---|
| 鲁·白色猫咪（Rou_1） | 新增 `burst` 3 阶，`has_burst` false→true；`range.mira` 由 simple 改为 burst_variant，补充爆发 1 阶后的范围（3x3 中间一行 3 格，社区推导） |
| 芮彼泰雅·贪婪之星（Refithea_1） | 爆发 1–3 阶文案去掉「自身」（繁/简/英） |
| 神圣悠丝缇亚·找回的命运（SacredJustia_1） | 爆发 1 阶繁中文案改为「每命中一個目標，傷害量額外增加 +80%」 |
| 帕莱特·奇迹紫罗兰（Palette_2） | `prestige` 新增特殊皮肤「奇迹馈赠」，保留缘分客人标记 |
| 艾尼尔·夜色流影兔女郎（Eleaneer_3） | `prestige` 由 null 改为缘分客人 |
| 神圣悠丝缇亚·纯白圣诞（SacredJustia_2）、夜樱·信念之拳（Yozakura_1）、马莫尼勒·奇迹圣诞（Mamonir_3） | `effect_tags` 更新 |

- 未入库的差异：角色资料/台词（BD2DB 导出 p）的改动，包括蕾拉英文台词、席比雅皮肤生日修正等，库内没有对应字段。
- CSV 只有白色猫咪一行的 `has_burst` 由 False 变为 True。`characters-overview.md` 和 `cooperation.json` 没有变化。
- 统计：有爆发数据的服装 59 → 60。角色 88、服装 194、召唤物 4、stub 0 不变。
- 4 套 SP 冲突服装的 SP/CD 在新包中没有变化；游戏内测试方案无需改动。
- 修改前备份在 `stage03/_backup_20261217_pre_sync/`。阶段 01/02、`character-skills.*`、`combat-logic.md` 未改动。

