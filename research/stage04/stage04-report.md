# 阶段 04 审核报告 — 玩法研究（魔兽追踪 / 公会战）

生成日期：2026-12-17（Asia/Shanghai）
负责人：BD玩法研究
状态：提交审核（请「提示词」汇总后交用户确认）

## 1. 交付物清单

| 文件 | 说明 |
|---|---|
| schema.json | 统一 Schema / $defs / 隔离校验约定 |
| schema.md | Schema 说明与 01/02/03/06 对接指南 |
| fiend-hunter-model.json / .md | 魔兽追踪独立玩法模型 |
| guild-raid-model.json / .md | 公会战独立玩法模型 |
| sources.md | 中英日韩来源清单 |
| gaps.md | 缺口、冲突、待实测与推荐默认 |
| src/ | 外部页抓取归档 + stage01 规则摘录 |
| validate_stage04.py | JSON 语法与隔离自检脚本 |

未修改：stage01/、stage02/、stage03/、ingame-test/、combat-logic.md、character-skills.*、project-brief.md、TEAM.md。

## 2. 核心结论

### 2.1 魔兽追踪

- 3×4、最多 3 队×5；换队/非最终技全灭均不重置 BOSS 技能循环（R97）。
- 基本轴固定 + 条件技插入；最终基本技强制全灭（R88）。
- Poise→Guard Down 跨队保留；领域跨队保留（R72）。
- 开场/回复 SP 每季变化；默认 cap 20。
- 弱点必杀：连锁 >3，全部位，至敌方回合结束（R63）。

### 2.2 公会战

- 5×5、单队 7 人；SP cap 30；可借 2 人（日限 3 次胜利扣次）。
- 技能必须建模 selection_type / ui_display（R96）。
- Overdrive、Break、兰斯洛特（6 回合、一次、0 SP 四技能）为专属。
- 个人分 = 通关分 + 回合分 + 借人分；Overkill 以 2026 BotAn 的 Lv15 为准。

### 2.3 关键差异对照

| 维度 | 魔兽追踪 | 公会战 |
|---|---|---|
| 棋盘 | 3×4 | 5×5 |
| 人数/队数 | 5×最多3队接力 | 7×1队 |
| SP cap | 默认20 | 30 |
| 借人 | 无 | 有（影响分数） |
| 技能选择 | 固定轴+条件触发 | 显式随机/触发/OD |
| 专属机制 | Poise、领域跨队、最终wipe循环 | 兰斯洛特、Break、Overdrive、侵略阶段(?) |
| 结束条件 | 最终基本技全灭或三队耗尽/通关 | 通关/团灭/放弃；无魔兽式最终wipe循环换队 |

## 3. 对接「BD模拟求解」摘要

- 入口：mode_id → 唯读对应 model JSON + 匹配 mode 的 BossTemplate。
- 状态字段：见各模型 simulator_state_hooks。
- 开关：configurable_flags（含阶段02 T1/T2/T3/T4/T7/T8；T5/T6 locked）。
- 校验：换队不重置指针（FH）；selection_type 必填（GR）；禁止跨模式字段。

## 4. 需用户审核确认的要点

1. 是否认可两套模型的隔离边界与差异表。
2. gaps.md G01–G06：哪些立即游戏内实测（尤其公会战 SP、换队 SP、Break 队列、兰斯洛特充能/出场技、侵略阶段是否仍在）。
3. 阶段02开关默认值是否可接受（仅作占位，不当作已裁定）。
4. 是否批准进入阶段 05（历史高分复现）前，先用当期练习关补齐 G01–G05。

## 5. 明确未做项

- 未写入任何编造的当期/历史 BOSS 具体数值表。
- 未实现可运行模拟器（属阶段 06）。
- 未复现历史高分排轴（属阶段 05）。
- 未修改 TEAM.md 进度句（由提示词统筹更新）。
- 韩文专页全文与公会战 SP 官方公告直链仍待补强。

## 6. 自检

运行：python3 /workspace/bd2/stage04/validate_stage04.py  
预期：全部 JSON 可解析；必需字段存在；两模式无交叉污染字段；flags 含 T1–T8 映射。
