# 阶段 04 来源清单（中英日韩）

生成日期：2026-12-17（Asia/Shanghai）

说明：本清单收录阶段 04 直接使用的外部与本地来源。验证状态指“对该来源整体可信度/时效”的标注，单条规则以模型 JSON 内字段为准。

## A. 英文

| ID | 来源 | URL | 覆盖主题 | 适用版本/抓取 | 语言 |
|---|---|---|---|---|---|
| E01 | BotAn — Fiend Hunter | https://botan14xd.github.io/BD2-Overview/content/fh/ | 赛程、3×4、3队、基本/条件技、Poise、换队不重置、伤害继承、排名 | 页脚 2026-12-03；本机抓取 2026-12-17 | EN |
| E02 | BotAn — Guild Raid | https://botan14xd.github.io/BD2-Overview/content/raid/ | 5×5、7人、技能类型、Overdrive、Break延后、借人、兰斯洛特、评分公式、Overkill Lv15 | 页脚 2026-12-03；抓取 2026-12-17 | EN |
| E03 | Miraheze — Guild Raid | https://browndust2.miraheze.org/wiki/Guild_Raid | SP30、借人、兰斯洛特技能表与充能描述、Break/Overdrive、决胜 | 抓取 2026-12-17 | EN |
| E04 | DotGG — Guild Raid Quick Start | https://dotgg.gg/brown-dust-2/guild-raid-quick-start-guide/ | 侵略防御战 Day1–3、兰斯洛特升级、BOSS防卫战、出场技说法 | 文内 2025-04-05；抓取 2026-12-17 | EN |

本地归档：stage04/src/botan_fh_live.md、botan_raid_live.md、mira_guild_raid.md、dotgg_guild_raid_quickstart.md

## B. 日文

| ID | 来源 | URL | 覆盖主题 | 适用版本/抓取 | 语言 |
|---|---|---|---|---|---|
| J01 | GameWith モンスターチェイサー | https://gamewith.jp/browndust2/536781 | 狩猎规则 SP 每期变化、最终攻击必杀、伤害继承、3链必杀说法（与用户确认冲突） | 更新 2026-12-17；抓取同日 | JA |
| J02 | 神ゲー攻略 ギルドレイド | https://kamigame.jp/browndust2/page/333860827557831660.html | 侵略/BOSS防卫阶段、兰斯洛特、随机预约说法、奖励表；Overkill 旧 Lv10 说法 | 文内更新 2025-12-16；抓取 2026-12-17 | JA |
| J03 | GameWith 当期魔兽攻略例 | https://gamewith.jp/browndust2/595598 | 当期狩猎实例（量产サンタロイド） | 抓取 2026-12-17 | JA |

本地归档：stage04/src/gamewith_fh.md、kamigame_fh_gr.md

## C. 繁中 / 简中

| ID | 来源 | URL | 覆盖主题 | 适用版本/抓取 | 语言 |
|---|---|---|---|---|---|
| C01 | Ludens — GNR-GH01 攻略 | https://www.ludens.com.tw/browndust2-gnr-gh01-dark-december/ | 多队接力、领域跨队、条件技（连锁阈值实例） | 2026-12-10；抓取 2026-12-17 | 繁中 |
| C02 | GameKee 机制文（阶段01已摘） | stage01/src/gk_mech.md 魔兽节 | 换队不重置、DoT跨队、反击按头、固定范围不受挑衅等 | 阶段01归档 | 简中 |
| C03 | BD2DB FRC 文档（阶段01已摘） | https://browndust2-db-docs.souseha.com/cn/formation-ratio-calculator/ | 环境/部位/免疫/SP检查、多队、魔兽自动选技 | 阶段01归档 | 繁中 |

本地归档：stage04/src/ludens_fh_gnr_gh01.md；并引用 stage01/src/frc_*.md、gk_mech.md

## D. 韩文

| ID | 来源 | URL | 覆盖主题 | 适用版本/抓取 | 语言 |
|---|---|---|---|---|---|
| K01 | namu.wiki 브라운더스트 2（主条目） | https://namu.wiki/w/브라운더스트_2 | 内容索引含 마물 추적자 / 길드 레이드 章节入口 | 阶段01 namu_main.md 摘录；2026-12 检索 | KO |
| K02 | Arca Live 频道攻略帖（社区） | https://arca.live/b/browndust2/… | 当期轴与配队（实例，非规则权威） | 检索命中 2026-12 | KO |

说明：未能在本轮稳定抓取到独立的 namu「마물 추적자/길드 레이드」专页全文；韩文规则交叉主要依赖主条目索引 + 英文/日文高密度专页。专页全文列入 gaps 待补。

## E. 本地已核定前置（只读引用，未修改）

| ID | 路径 | 用途 |
|---|---|---|
| L01 | stage01/knowledge-base.json/.md | R14/R46/R63/R72/R88/R90/R96/R97 等 |
| L02 | stage01/src/botan_fh.md、botan_raid.md | 与线上 BotAn 对照 |
| L03 | stage02/damage-model.json、stage02-report.md | T1–T8 开关口径 |
| L04 | stage03/schema.md | 字段命名风格 |
| L05 | TEAM.md / project-brief.md | 分工与隔离硬规则 |

## F. 用户确认（优先）

| 项 | 日期 | 内容 |
|---|---|---|
| R63 | 2026-12-16 | 弱点连锁 >3（非>=3）；必杀对全部位 |
| R96 | 2026-12-16 | 公会战技能显示随机或触发 |
| R97 | 2026-12-16 | 魔兽换队后技能循环不重置 |
| R41/R45/R04 等 | 2026-12-16 | SP 同回不可用、超上限丢失、敌方回合前不调站等 |
