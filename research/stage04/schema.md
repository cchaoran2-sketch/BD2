# 阶段 04 Schema 说明与对接指南

生成日期：2026-12-17（Asia/Shanghai）
状态：提交审核
关联文件：schema.json、fiend-hunter-model.json、guild-raid-model.json

## 1. 设计目标

为「BD模拟求解」提供可校验的数据契约，并强制：

1. **模式隔离**：fiend_hunter 与 guild_raid 不得混用规则、字段语义、校验器分支。
2. **来源可追溯**：规则带 verification_status / source / version。
3. **争议参数化**：阶段 02 未裁定项（T1/T2/T3/T4/T7/T8）与玩法缺口一律进入 configurable_flags，不得写死为定论。
4. **用户确认锁定**：R63（弱点连锁 >3 全部位必定致命）、R96（公会战技能显示随机/触发）、R97（魔兽换队不重置技能循环）、R41/R45（SP 同回不可用/超上限丢失）等默认锁定。

## 2. 文件角色

| 文件 | 角色 |
|---|---|
| schema.json | JSON Schema + $defs（AnnotatedRule / ConfigurableFlag / 两套 BossTemplate） |
| fiend-hunter-model.json | 魔兽追踪玩法模型实例 |
| guild-raid-model.json | 公会战玩法模型实例 |
| *-model.md | 人类可读说明（与 JSON 同口径） |

## 3. 与阶段 01 / 02 / 03 / 06 对接

### 3.1 阶段 01（基础规则）

直接继承并引用：R01/R04/R14/R23/R31/R38–R46/R52/R55–R57/R58–R63/R72/R77/R88/R90/R96/R97 等。
玩法模型不重新裁定已用户确认项。

### 3.2 阶段 02（伤害）

- 乘区、特殊伤害类型字段口径对齐 damage-model.json。
- 不依赖未裁定 T1/T2/T3/T4/T7/T8 的单一取值；模拟器通过同名 configurable_flags 切换。
- T5/T6：按 TEAM.md，已按阶段 01 用户确认口径固定（gt_3、跨服装叠加），flag 带 locked: true。

### 3.3 阶段 03（角色）

- 站位/范围坐标沿用阶段 03 range.mira 约定（3x3/5x5、row-col）。
- SP/CD/爆发字段继续由角色库提供；玩法层只提供模式资源规则（上限、开场、回复、换队）。

### 3.4 阶段 06（模拟求解）

建议加载流程：

1. load mode_id
2. 只加载对应 *-model.json
3. apply configurable_flags（尊重 locked）
4. load season BossTemplate（mode 必须匹配）
5. init simulator_state_hooks.required_state_fields
6. run event hooks（team switch / overdrive / lancelot / break …）
7. damage via stage02 engine

合法性校验器应分模式注册：

- FH：最多 3 队、每队 ≤5、角色不重复、换队不重置 boss_basic_skill_pointer、最终基本技强制结束等。
- GR：单队 ≤7、借人 ≤2、SP cap=30、技能 selection_type/ui_display 必填、兰斯洛特最多召唤一次等。

## 4. Boss 模板隔离约束

| 约束 | FiendHunterBossTemplate | GuildRaidBossTemplate |
|---|---|---|
| mode const | fiend_hunter | guild_raid |
| 棋盘 | 3×4 | 5×5 |
| 队伍 | max 3×5 | 1×7 |
| SP cap 默认 | 20（可被当期规则覆盖） | 30 |
| 专属 | poise、条件技 per_team、最终 wipe | lancelot、overdrive、借人、selection_type |
| 禁止混入 | lancelot / borrow / invasion | 多队接力 / poise 作为标准机制 |

## 5. 技能选择类型（公会战重点）

selection_type ∈ fixed_sequence | random_from_pool | conditional_trigger | overdrive_unlock
并要求 ui_display ∈ random | trigger | fixed | overdrive，落实用户确认 R96。

魔兽模型使用固定基本轴 + 条件触发，不要复用公会战 random 池语义。

## 6. 验证状态枚举

已验证 | 社区推导 | 待验证 | 用户确认

## 7. 未做项（Schema 层）

- 未内置具体当期 BOSS 数值表（避免编造）。
- 交付 validate_stage04.py 做结构/隔离自检（不依赖外部 jsonschema 包亦可跑基础检查）。
