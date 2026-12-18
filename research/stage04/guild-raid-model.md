# 公会战（Guild Raid）玩法模型

生成日期：2026-12-17（Asia/Shanghai）
结构化数据：guild-raid-model.json
状态：提交审核

## 0. 隔离声明

本文件规则仅适用于公会战（阶段01亦称「工会战」）。禁止套用魔兽的 3 队接力 / Poise / 最终基本技循环换队语义。

## 1. 流程与棋盘

| 项 | 规则 | 状态 |
|---|---|---|
| 周期 | 约每4周一期，持续约1周 | 已验证 |
| 侵略防御战 | 常见记载 Day1–3，养兰斯洛特 | 社区推导（2025资料）；2026是否仍在 → 待验证 flag |
| BOSS防卫战 | 5×5，7人，单队，可反复挑战 | 已验证 |
| SP 上限 | 30 | 已验证（R46/Mira） |
| 开场/回复 SP | 来源不一（15/5 或 16/6 等） | 待验证 |
| 借人 | 最多2人；每日3次，胜利才扣；练习不扣 | 已验证 |
| 死亡时间 | 无 | 已验证（R90） |

## 2. BOSS 结构与技能

- 15 级任选；最佳成绩保留。
- 技能类型：Basic / Conditional / Overdrive（常见约 50% HP）。
- 用户确认（R96）：技能会显示是随机还是触发；Schema 强制 selection_type + ui_display。
- 预约结果通常在我方行动前可观察（可观察随机）。
- 弱点必杀规则同魔兽：连锁 >3（R63）。
- Break：跳过 BOSS 回合；BotAn 称技能延后；Mira/关键词倾向取消预约 → 冲突，见 gr_break_skill_queue_behavior。
- BOSS 攻击不可回避；部位不可击退/沉默。

## 3. 兰斯洛特（专属）

- 不占格子/编队位；每场最多召唤 1 次；持续 6 回合；可充能满后延迟召唤，但召唤后倒计时不可暂停。
- 充能：Mira＝连锁+已损失HP；神ゲー＝连锁+承伤 → 待实测。
- 技能（Mira 表，SP=0）：
  - Redeeming Strike：高倍纯粹物理 + Break2 + Vulnerability200%2T（CD7）
  - Arondight Rush：9 hit 叠连锁（CD1）
  - Radiant Combat Mastery：固定伤害+出血（CD1）
  - Blessing of the Lake：+25 SP 并重置我方（除自己）CD（CD7）
- DotGG（2025）称出场必放 Redeeming Strike，与 BotAn/Mira「自选+CD」不完全一致 → flag gr_lancelot_entry_skill。

## 4. 评分

个人分 = ClearScore（Lv×500，Lv15=7500） + TurnBonus（80-3*(Turn-1)） + SupportBonus（4/3/0）。
Overkill：2026 BotAn 记载仅 Lv15；旧资料 Lv10 不采用。
公会 Overkill 决胜取前10（BotAn）vs 前3（Mira）→ 待确认。

## 5. 模拟器状态要点

必选：HP 比例与 Overdrive、技能观察值（random/trigger）、Break 剩余、兰斯洛特量表/剩余回合/技能CD、借人数量、每格连锁、弱点必杀窗口、SP(cap30)。

## 6. 参数化开关（节选）

gr_start_sp / gr_per_turn_sp / gr_invasion_phase_enabled / gr_break_skill_queue_behavior / gr_lancelot_charge_formula / gr_lancelot_entry_skill / gr_overkill_top_n + 阶段02开关。
