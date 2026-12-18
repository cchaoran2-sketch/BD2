# 阶段 04 缺口 / 争议 / 版本差异 / 待实测清单

生成日期：2026-12-17（Asia/Shanghai）

原则：拿不准的不编造；全部进入 configurable_flags 或本清单。

## 1. 最高优先级（影响模拟器正确性，建议用户尽快实测/裁定）

| ID | 主题 | 冲突/未知 | 推荐默认 | 对求解影响 |
|---|---|---|---|---|
| G01 | 公会战开场 SP / 每回合回复 | 社区 15/5 vs 16/6 等；R46 留阶段04 | from_season（读当期） | 首回合爆发与整场 SP 曲线 |
| G02 | 魔兽换队后 SP | 重置开场值 vs 继承剩余 | season_rule / 实测前参数扫描 | 多队 SP 预算 |
| G03 | Break 技能队列 | BotAn：延后；Mira/关键词：取消预约 | delay_queue（BotAn 2026） | Break 后下一招预测 |
| G04 | 兰斯洛特充能公式 | Mira：连锁+已损失HP；神ゲー：连锁+承伤 | from_ingame_measure | 召唤时机 |
| G05 | 兰斯洛特出场技 | DotGG：强制 Redeeming Strike；BotAn/Mira：自选+CD | player_choice_with_cd | Break 窗口排轴 |
| G06 | 2026 是否仍有侵略防御战 | 神ゲー/DotGG 有；BotAn 2026 专页未展开 | from_season_ui | 兰斯洛特强度来源（非核心战斗状态机） |

## 2. 高优先级（影响伤害精度或跨队状态）

| ID | 主题 | 说明 | 推荐默认 | 影响 |
|---|---|---|---|---|
| G07 | 多部位是否共享总血量 | 未见部位独立清空权威说明 | shared_pool_part_hitboxes | 通关判定 |
| G08 | 跨队 DoT 面板快照 | GameKee：按施加队无buff面板 | 保留为社区推导，可开关 | 二队伤害 |
| G09 | 反击按头部结算例外列表 | GameKee：小公主例外 | 按服装白名单 | 反击轴 |
| G10 | 公会 Overkill 取前 N | BotAn top10 vs Mira top3 | top10 | 仅公会决胜 |
| G11 | 结算绝对时刻 | BotAn 15:00 UTC vs Mira 重置前约9小时 | 记录差异，不进战斗模拟 | 赛程工具 |

## 3. 阶段 02 未裁定（玩法层只做开关，不依赖结论）

| Flag | 对应 | 默认 | 状态 |
|---|---|---|---|
| stage02_T1_element_resist_default | 属性抵抗 50% vs 25% | ludens_50 | 待验证 |
| stage02_T2_rounding_mode | 取整模式 | botan_early_floor | 待验证 |
| stage02_T3_fixed_vs_energy_guard | 固定伤害 vs 能量防卫 | guard_blocks | 待验证 |
| stage02_T4_dot_uses_current_chain | DoT 是否吃连锁加伤 | no | 待验证 |
| stage02_T7_consumed_damage_zones | 消耗伤害乘区 | placeholder | 待验证 |
| stage02_T8_third_party_absolute_mult | 第三方绝对倍率 | ingame_text_priority | 待验证 |

T5/T6：按 TEAM.md 已锁定为用户确认口径（>3；跨服装叠加）。

## 4. 来源冲突已裁定（记录，不再当作缺口）

| 主题 | 不采用 | 采用 |
|---|---|---|
| 弱点必杀阈值 | GameWith「3以上」(>=3) | 用户确认 >3（R63） |
| 公会战技能全随机/全固定 | 神ゲー旧“三种随机预约”一概而论；或“全固定” | 用户确认：UI 显示随机或触发（R96） |
| 魔兽换队重置循环 | 旧巴哈分支说法 | 用户确认不重置（R97）+ BotAn/GameKee |
| Overkill 适用等级 | 神ゲー 2025 写 Lv10 | BotAn 2026 写 Lv15 |

## 5. 资料补全缺口

- 韩文 namu 마물 추적자 / 길드 레이드 专页全文未稳定抓取。
- 公会战当期开场/回复 SP 缺少 2026-12 官方公告直链摘录。
- 未写入任何虚构 BOSS 数值；历史高分复现留阶段 05。
- 侵略防御战在 2026-12 的准确结构需游戏内 UI 截图确认。

## 6. 对「BD模拟求解」的接入建议

1. 启动时必须选择 mode；禁止默认合并两套规则。
2. locked flags 仅允许 debug 覆盖并打日志。
3. 对 G01–G05 做敏感性扫描，再输出“依赖未定参数”的置信区间说明。
4. BossTemplate.mode 与当前 mode 不一致时直接校验失败。
