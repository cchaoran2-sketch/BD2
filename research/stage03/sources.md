# 阶段 03 来源清单

收集日期：2026-12-16（Asia/Shanghai）

## 主要数据源

| ID | 来源 | 语言 | 链接 / 路径 | 适用版本 / 备注 | 本地归档 |
|---|---|---|---|---|---|
| S01 | BD2DB 棕色尘埃2图鉴（角色/服装数据包） | 中/繁/英/日/韩 | https://browndust2-db.souseha.com/cn/ | 站点注明含 2026-12-03 版本更新；本库基于已落盘的 `wiki/dbc.js`（2026-12-16） | `src/bd2db_cn_home.html`；原始包仍在 `/workspace/bd2/wiki/dbc.js` |
| S02 | 既有整理 `character-skills.json/csv` | 中/英 | `/workspace/bd2/character-skills.json` | 2026-12-16 从 BD2DB 提取；**本阶段未修改该文件** | 引用，不改写 |
| S03 | Miraheze Brown Dust 2 Wiki · Character | 英 | https://browndust2.miraheze.org/wiki/Character | 角色总览；88 角色 | `src/miraheze_character.md` |
| S04 | Miraheze 服装页 + `Template:Range` | 英 | 例：https://browndust2.miraheze.org/wiki/Palette/Miracle_Violet | 范围格子、SP/CD 维基写法；社区维护 | `src/miraheze_palette_miracle_violet.md`；`src/mira_raw/*` |
| S05 | BD2DB 召唤物包 `dbs.js` | 多语 | `/workspace/bd2/wiki/dbs.js` | 4 个召唤物技能与倍率 | `src/bd2db_summons_dbs.js` |
| S06 | Ludens 养成说明（潜能/爆发/刻印概念） | 繁中 | https://www.ludens.com.tw/browndust2-growth-guide/ | 2026-11-14；用于理解潜能/爆发字段语义，非逐技能数值源 | `src/ludens_growth_guide.md` |

## 交叉核对与冲突对照用页面

| ID | 内容 | 语言 | 备注 |
|---|---|---|---|
| S07 | Palette / Miracle Violet 服装页 | 英 | SP Mira 4→3 vs BD2DB 5→4 |
| S08 | Mamonir / Night of Death | 英 | SP Mira 4→2 vs BD2DB 4→3 |
| S09 | Rubia / The Empress of the Ocean | 英 | SP 差；用户指 2026-12-03 平衡可解释 |
| S10 | Levia / Overheat | 英 | SP 差；同上 |
| S11 | Valze / Dominant Santa | 英 | 2026-12-17 上线；截至 2026-12-17 复查，技能/潜能/爆发段仍在注释中为空（页面仅 2026-12-09 创建版本）。本次回填不依赖此页 |

上述 S07–S11 原文见 `src/mira_raw/`。

## 辅助索引

| ID | 来源 | 语言 | 链接 | 用途 |
|---|---|---|---|---|
| S12 | DotGG Characters 列表 | 英 | https://dotgg.gg/brown-dust-2/characters/ | 角色/服装目录交叉 |
| S13 | Ludens 服装图鉴站 | 繁中 | https://guide.ludens.com.tw/browndust2/costumes/ | 目录与说明 |
| S14 | 巴哈 BD2DB 介绍帖 | 繁中 | https://forum.gamer.com.tw/C.php?bsn=76207&snA=11042 | 工具背景 |

## 范围图案专用说明

- BD2DB 仅提供 `range` 代码（如 `fire_006`）与潜能 Range 替换码（如 `fire_036`），**本地数据包中无格子坐标表**。
- 格子图案来自 Miraheze `{{Range|…}}` 模板参数，已解析进 `range.mira`，验证状态标为**社区推导**。
- 预设名 `all3x3` / `cross3x3` / `diamond5x5` 的展开见 `src/range_catalog_summary.json`（`diamond5x5` 为按常见菱形约定展开，若与游戏 UI 有出入需实测）。

## 未作为本阶段数值源的材料

- 韩文近期技能全文检索不足，未单独建韩文数值源。
- 神ゲー攻略等日文单角色页未批量抓取技能表（目录级检索已做）；数值仍以 BD2DB 为准。

## 2026-12-17 更新：Valze / Dominant Santa（禁忌圣诞）上线后回填

核对日期：2026-12-17（Asia/Shanghai）

| ID | 来源 | 语言 | 链接 | 用途 / 结果 | 本地归档 |
|---|---|---|---|---|---|
| S15 | BD2DB 角色/服装数据包 `db-characters`（站点主包 `assets/db-characters-JMygxQGQ.js`） | 中/繁/英/日/韩 | https://browndust2-db.souseha.com/cn/characters/Valze （数据包：https://browndust2-db.souseha.com/assets/db-characters-JMygxQGQ.js） | **主数值源**。已收录 `Valze_2`（game_id 068002）：多语言名、技能名、+0..+5 的 SP/CD/VALUE、范围码 `dark_066`、潜能 P3 改为 `dark_071`、潜能树、爆发、effects、皮肤「王牌猎人」 | `src/ds/db-characters.js`；提取结果 `src/ds/valze2_extract.json` |
| S16 | 神ゲー攻略 · ドミナント・サンタ（バルゼ）の評価とスキル | 日 | https://kamigame.jp/browndust2/page/453716611329728489.html | 交叉核对：+0..+5 技能文本、SP 4→3、CT 3、潜能、爆发、获取「ガチャで入手」、范围图；页面更新 2026/12/17 13:02 | `src/ds/kamigame.html`、`src/ds/kg_range_base.png`、`src/ds/kg_range_expanded.png` |
| S17 | GameWith · ドミナント・サンタ(バルゼ)の評価とおすすめ凸 | 日 | https://gamewith.jp/browndust2/595343 | 交叉核对：初始 SP 4 / +5 SP 3、CT 3、各级倍率、潜能、爆发、范围图（基础 / 最大）；页面更新 2026年12月17日12:29 | `src/ds/gamewith.html`、`src/ds/gw_range1_194.png`、`src/ds/gw_range2_194.png` |
| S18 | Miraheze · Valze/Dominant Santa（2026-12-17 复查） | 英 | https://browndust2.miraheze.org/wiki/Valze/Dominant_Santa | 仍只有基础资料（id 068002、releaseDate 2026-12-17、hasBurst 1、hasSpecialSkin 1、isLimited 0、isDrawable 1）；技能段仍注释为空 | `src/ds/mira_ds.txt`；`src/mira_raw/costume__Valze_Dominant_Santa_20261217.txt` |

范围格子说明：Mira 本页没有 Range 模板。库内 `dark_066` 在其他服装（Blade_3 温泉剑客）上的 Mira 图案唯一，为 3x3 十字 5 格；`dark_071` 在 Valze_1（叛夜）上为 5x5 的 10 格。两者与 GameWith 基础/最大范围图、神ゲー攻略范围图一致，故按范围码对应写入，状态仍为**社区推导**。

附带观察（未写入本库）：与 2026-12-16 的 `wiki/dbc.js` 相比，新 BD2DB 包中其他服装只有少量变化——Rou_1（白色猫咪）新增爆发数据；Refithea_1、SacredJustia_1 爆发文案措辞调整；若干皮肤/标签变化。当时只回填了 Dominant Santa；这些变化已在用户确认后同步，清单见下方「补充」一节。

## 2026-12-17 补充：同步 BD2DB 新包中的其他服装变动

核对日期：2026-12-17（Asia/Shanghai）。用户确认「这次服装变动一并加进去」后同步。
对比对象：旧包 `/workspace/bd2/wiki/dbc.js`（2026-12-16）与新包 `src/ds/db-characters_now.js`（2026-12-17 再次下载，与上午抓取的 `src/ds/db-characters.js` MD5 相同：`48b86562…5dd4`）。召唤物包 `db-summons` 与旧 `wiki/dbs.js` 完全相同。

| 服装 | BD2DB 导出 | 变动 | 是否同步到库 |
|---|---|---|---|
| Rou_1 鲁·白色猫咪 | c、d | `burst` 由 null 变为 3 阶：1 阶 Range → `dark_052`（额外 SP 1）；2 阶衝撞傷害量 +50%（VALUE1 +50，额外 SP 1）；3 阶流血傷害量 +85%（VALUE2 +85，额外 SP 1） | 是：`burst`、`has_burst` false→true；`range.mira` 增加爆发形态（社区推导） |
| Refithea_1 芮彼泰雅·贪婪之星 | c、d | 爆发 1–3 阶文案去掉「自身」：繁「自身致命傷害強化 +50%」→「致命傷害強化 +50%」；简「自身暴击伤害提升+50%」→「暴击伤害强化+50%」；英「Crit DMG Reinforcement +50% to self」→「Crit DMG Reinforcement +50%」；日文同样去掉「自身の」 | 是：`burst[].text_tw/cn/en` |
| SacredJustia_1 神圣悠丝缇亚·找回的命运 | c、d | 爆发 1 阶繁中文案「每個目標的額外傷害量 80%」→「每命中一個目標，傷害量額外增加 +80%」；中、英、日、韩文案未变 | 是：`burst[0].text_tw` |
| Palette_2 帕莱特·奇迹紫罗兰 | e、p | 新增特殊皮肤「奇蹟贈禮 / 奇迹馈赠 / Miracle Present」，原缘分客人标记保留；新增该皮肤的角色资料 | 是：`prestige`；皮肤资料（p）不在库内字段 |
| Eleaneer_3 艾尼尔·夜色流影兔女郎 | e | 新增缘分客人（fatedGuest）标记 | 是：`prestige` null → fatedGuest |
| SacredJustia_2 神圣悠丝缇亚·纯白圣诞 | g | 效果标签新增「SP消耗減少」 | 是：`effect_tags` |
| Yozakura_1 夜樱·信念之拳 | g | 效果标签新增「脆弱」「輔助」 | 是：`effect_tags` |
| Mamonir_3 马莫尼勒·奇迹圣诞 | g | 效果标签新增「防護罩」 | 是：`effect_tags` |
| Layla_1 蕾拉·创造铁砧 | p | 英文台词 10 条改写 | 否：角色资料/台词不在库内字段 |
| Mamonir_3 马莫尼勒·奇迹圣诞 | p | 日文所属/职位简介措辞调整 | 否：同上 |
| Sylvia_2 席比雅 特殊皮肤 | p | 生日由错误值「46180」修正为「6月7日」（简/英/繁） | 否：同上 |
| Wiggle_1 威格·炸弹狂 | p | 英文生日简介拼写 come→comes | 否：同上 |
| Palette_2_special、Valze_2_special | p | 新增皮肤角色资料 | 否：同上 |

Rou_1 爆发 1 阶范围 `dark_052` 的格子：当前服装中没有其他使用者。BD2DB 平衡历史快照（2025/06/19）里艾尼尔·穿透魔弓的范围是 `dark_052`；Mira 该页版本记录显示它在 2 周年调整前的范围是 `{{Range|3x3|cells=2-1,2-2,2-3|targetcell=2-2}}`。神ゲー攻略白猫页爆发 1 阶「スキル範囲増加」附图同样是 3x3 中间一行的左右两格加中央目标格。据此写入 variant，状态为社区推导。
- 神ゲー攻略 白猫：https://kamigame.jp/browndust2/page/273139421002334546.html （`src/ds/kg_rou_whitecat.html`、`src/ds/kg_rou_range.png`）
- GameWith 白猫：https://gamewith.jp/browndust2/526309 （`src/ds/gw_rou_whitecat.html`；其范围图只显示单体基础范围）
- Miraheze 白猫：https://browndust2.miraheze.org/wiki/Rou/White_Cat （`src/ds/mira_rou_whitecat.txt`，页面未列爆发）
