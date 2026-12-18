# 阶段 03 字段说明（schema）

适用文件：`/workspace/bd2/stage03/characters.json`、`characters.csv`  
收集日期：2026-12-16（Asia/Shanghai）  
更新：2026-12-17，Valze / Dominant Santa 由 stub 回填为 BD2DB `Valze_2`，字段结构不变。  
更新：2026-12-17，同步 BD2DB 新包中其他服装变动（爆发、皮肤/缘分客人、effect_tags），字段结构不变。  
本阶段无游戏内实测；验证状态均为资料层标注。

## 1. 顶层结构

| 字段 | 含义 |
|---|---|
| `meta` | 元数据：角色数、服装数、来源、统计 |
| `bucket_to_damage_zone` | BD2DB modifier.bucket → 阶段 02 伤害乘区 |
| `stat_debuff_to_damage_zone` | 属性减益 statKey → 阶段 02 乘区 |
| `damage_type_map` | effects.damage.damage_type → 中文名与阶段 02 特殊伤害表 |
| `characters[]` | 角色列表 |
| `summons[]` | 召唤物技能（来自 BD2DB summons 包） |
| `cooperation` | 由 effects 归纳的配合关系标签索引 |

## 2. 角色（character）

| 字段 | 含义 | 对接 |
|---|---|---|
| `character_id` | 英文 ID（如 Lathel） | 稳定主键 |
| `game_id` | 游戏内编号 | |
| `names.cn/tw/en/ja/ko` | 多语言名 | |
| `element` | 属性：火/水/风/光/暗 | 阶段 01 属性克制；阶段 02 属性乘区 |
| `attack_type` | 物理 / 魔法 | 阶段 02 缩放属性与防御类型 |
| `star` | 星级 | |
| `target_type` | 普攻目标类型（直击等） | 阶段 01 目标选择 |
| `knockback_dir` | 击退方向 | 阶段 01 击退 |
| `base_stats_max_level` | 满级基础面板 atk/hp/cr/cdmg/def/mr | 模拟器面板输入；**不是**账号实装值 |
| `engraving` | 刻印加成 | 角色养成；阶段 07 再接账号 |
| `awakening` | 觉醒加成 | 同上 |
| `verification` | 来源与状态 | |

## 3. 服装（costume）

### 3.1 标识与文本
- `costume_id`、`game_id`、`names`、`skill_names`、`skill_text`（cn/tw/en/ja/ko 及 lv0/lv5 展开）
- `effect_tags`：BD2DB 标签（繁中）

### 3.2 战斗基础（对接阶段 01）
| 字段 | 含义 | 阶段 01 |
|---|---|---|
| `target` | 技能目标（最前方/跳过等） | 目标选择 |
| `hit_count_chain` | 连锁段数（技能命中段数） | 连锁累加 |
| `sp_by_level[0..5]` | 各强化 SP | SP 预算；**本回合回复的 SP 不可同回合使用**（用户确认） |
| `cd_by_level[0..5]` | 各强化 CD（含敌方回合计数） | 冷却：第 t 放 CD=c，第 t+c+1 再用 |
| `range.code` | BD2DB 范围代码（如 fire_006） | 站位/命中 |
| `range.mira` | Mira `Template:Range` 解析结果 | 格子图案；状态多为**社区推导** |
| `summons` | 关联召唤物 | |

**范围坐标约定（Mira）：**
- `grid`：`3x3` / `5x5` / `ALL`
- `cells`：命中格，`row-col`，左上多为 1-1；或预设名 `all3x3` / `cross3x3` / `diamond5x5`
- `target_cell`：主目标格
- `kind=potential_variant`：`base` 为默认，`variant` 多为潜能解锁后范围
- `kind=burst_variant`：第二形态多为爆发解锁范围

### 3.3 强化与数值（不默认满强）
| 字段 | 含义 |
|---|---|
| `levels[i].enhance` | 强化等级 i = 0..5 |
| `levels[i].sp` / `cd` | 该级 SP/CD |
| `levels[i].values.VALUEn` | 该级技能数值（**未**代入潜能/爆发） |
| `permanent_stats` | 服装常驻属性（穿上即有效） |
| `bonding_stats` | 亲密度/绑定相关属性 |
| `possible_sp_list` | BD2DB 列出的可能 SP 集合 |

### 3.4 潜能与爆发（分开列出）
| 字段 | 含义 | 对接 |
|---|---|---|
| `skill_potential[]` | 技能潜能；`switches` 表示对 VALUEn 的加减 | 计算时可选叠加到 `levels[].values` |
| `skill_potential[].type=Range` | 潜能改范围代码 | 替换 `range.code` |
| `potential_tree` | 完整潜能树（含 A–E 小节点与 P1–P3） | 养成；非常驻战斗流程 |
| `burst[]` | 爆发 1–3 阶；`sp_cost` 额外 SP；`switches` | 阶段 01 爆发规则；**2026-08-27 后资料优先** |
| `has_burst` | 是否有爆发 | |

### 3.5 效果结构化（对接阶段 01 触发时点 + 阶段 02 乘区）
`effects[]` 主要字段：

| 字段 | 含义 |
|---|---|
| `kind` | damage / modifier / cost / heal / resource / state / … |
| `trigger` | beforeHit / onHit / afterFirstHit / afterAction / …（阶段 01 时点） |
| `order` | 同触发内顺序 |
| `target` / `apply_target` | 选择与阵营 |
| `fn` | BD2DB 计算器函数名 |
| `damage.damage_type` | normal/fixed/pure/hp/… → `damage_type_map` → 阶段 02 特殊伤害表 |
| `damage.value_ref` | 如 VALUE1，需结合 `levels[].values` |
| `damage.hit_count` | 段数 |
| `modifier.bucket` | ATK% / MATK% / CR / CDMG / ADMG / DMG / Chain / … |
| `modifier.damage_zone` | 映射到阶段 02 乘区 id（如 atkBuffMult） |
| `modifier.role` | deal / take / shield / stat |
| `modifier.duration` | 持续回合（含敌方回合计数，阶段 01） |
| `cost` | 自伤等消耗 |

**缩放属性：** `scale_attr` 为 ATK / MATK / MAX_HP 等，供阶段 02 `scaleStat` 使用。

### 3.6 配合关系
- `synergy_tags` / `synergy_details`：仅由结构化 effects 归纳
- 顶层 `cooperation.by_tag`：按标签汇总服装列表
- **不是**攻略推荐，**不**表示用户拥有这些角色

### 3.7 校验与冲突
- `verification.status`：已验证 / 社区推导 / 待验证 / 来源冲突
- `sp_conflict`：Mira 与 BD2DB 的 SP 对照（若有）
- `balance_history`：BD2DB 技能快照历史（若有）

## 4. CSV 可读版

`characters.csv` 为扁平行：每套服装一行，含 SP/CD 串、范围摘要、配合标签、校验状态。完整 effects / 潜能树仍以 JSON 为准。

## 5. 与阶段 01 / 02 的显式对接

1. **行动与资源：** SP/CD、目标、段数、触发时点 → 阶段 01 回合模型。  
2. **乘区：** `modifier.damage_zone.zone`、`damage_type`、`scale_attr` → 阶段 02 公式。  
3. **未自动处理：** 逐步取整（T2）、属性抵抗默认值（T1）、固定伤害 vs 能量防卫（T3）等阶段 02 争议；本库只提供输入字段。  
4. **用户已确认可写入排轴假设的机制：** 同回合 SP 不可用、弱点连锁 >3 全部位必定致命、同类增益可跨服装叠加、先发制人进冷却等——见阶段 01 知识库，不在本文件重复裁定。
