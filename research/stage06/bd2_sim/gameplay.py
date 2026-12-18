#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""玩法适配器接口：预留给阶段 04 魔兽追踪 / 公会战模型。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .config import RuleConfig
from .models import BattleState, EnemyPart, RotationPlan, UnitBuild, UnitState, Violation


@dataclass
class GameplaySetup:
    max_turns: int = 10
    party_size: int = 5
    starting_sp: int = 4
    sp_cap: int = 20
    sp_regen_per_turn: int = 4
    enemy_rows: int = 3
    enemy_cols: int = 3
    player_rows: int = 3
    player_cols: int = 3
    extras: Dict[str, Any] = field(default_factory=dict)


class GameplayAdapter(ABC):
    """阶段 04 两套玩法模型的接入点。"""

    name: str = "abstract"

    @abstractmethod
    def setup(self) -> GameplaySetup:
        raise NotImplementedError

    @abstractmethod
    def initial_enemies(self) -> List[EnemyPart]:
        raise NotImplementedError

    def validate_party(self, party: Sequence[UnitBuild]) -> List[Violation]:
        setup = self.setup()
        violations: List[Violation] = []
        if len(party) > setup.party_size:
            violations.append(
                Violation(
                    turn=None,
                    unit_id=None,
                    rule_code="PARTY_SIZE",
                    message=f"party size {len(party)} > max {setup.party_size}",
                )
            )
        return violations

    def on_player_turn_start(self, state: BattleState, config: RuleConfig) -> BattleState:
        return state

    def on_enemy_turn(self, state: BattleState, config: RuleConfig) -> BattleState:
        """默认空敌方回合；阶段 04 可注入 BOSS 行动轴。"""
        return state

    def on_turn_end(self, state: BattleState, config: RuleConfig) -> BattleState:
        return state

    def is_battle_over(self, state: BattleState) -> bool:
        setup = self.setup()
        if state.turn > setup.max_turns:
            return True
        if all(not e.alive or e.hp <= 0 for e in state.enemies):
            return True
        if all(not u.alive for u in state.units):
            return True
        return False

    def score(self, state: BattleState) -> float:
        """默认评分：累计伤害。"""
        return float(state.cumulative_damage)

    def survival_ok(self, state: BattleState) -> bool:
        return any(u.alive for u in state.units)


class GenericSandboxAdapter(GameplayAdapter):
    """阶段 06 测试用最小适配器。"""

    name = "generic_sandbox"

    def __init__(
        self,
        *,
        max_turns: int = 5,
        party_size: int = 5,
        starting_sp: int = 10,
        sp_cap: int = 20,
        sp_regen_per_turn: int = 4,
        enemies: Optional[List[EnemyPart]] = None,
        enemy_script: Optional[Any] = None,
    ):
        self._setup = GameplaySetup(
            max_turns=max_turns,
            party_size=party_size,
            starting_sp=starting_sp,
            sp_cap=sp_cap,
            sp_regen_per_turn=sp_regen_per_turn,
        )
        self._enemies = enemies or [
            EnemyPart(
                part_id="boss_core",
                name="Sandbox Core",
                row=2,
                col=2,
                hp=1_000_000,
                max_hp=1_000_000,
                def_pct=0.0,
                mres_pct=0.0,
                element="暗",
                is_weak_point=True,
            )
        ]
        self._enemy_script = enemy_script

    def setup(self) -> GameplaySetup:
        return self._setup

    def initial_enemies(self) -> List[EnemyPart]:
        import copy
        return copy.deepcopy(self._enemies)

    def on_enemy_turn(self, state: BattleState, config: RuleConfig) -> BattleState:
        if callable(self._enemy_script):
            return self._enemy_script(state, config)
        return state


class FiendHuntAdapter(GameplayAdapter):
    """魔兽追踪适配器骨架（阶段 04 接入）。"""

    name = "fiend_hunt"

    def __init__(self, *, max_turns: int = 10, party_size: int = 5):
        self._setup = GameplaySetup(max_turns=max_turns, party_size=party_size)
        self.boss_id: Optional[str] = None
        self.unimplemented = True

    def setup(self) -> GameplaySetup:
        return self._setup

    def initial_enemies(self) -> List[EnemyPart]:
        # 占位：阶段 04 提供真实多部位布局
        return [
            EnemyPart(
                part_id="fh_placeholder",
                name="FiendHuntPlaceholder",
                row=2,
                col=2,
                hp=1.0,
                max_hp=1.0,
                is_weak_point=True,
            )
        ]

    def validate_party(self, party: Sequence[UnitBuild]) -> List[Violation]:
        vs = super().validate_party(party)
        vs.append(
            Violation(
                turn=None,
                unit_id=None,
                rule_code="ADAPTER_STUB",
                message="FiendHuntAdapter 为骨架：等待 stage04 魔兽追踪模型接入",
            )
        )
        return vs


class GuildRaidAdapter(GameplayAdapter):
    """公会战适配器骨架（阶段 04 接入）。"""

    name = "guild_raid"

    def __init__(self, *, max_turns: int = 20, party_size: int = 5):
        self._setup = GameplaySetup(max_turns=max_turns, party_size=party_size)
        self.unimplemented = True

    def setup(self) -> GameplaySetup:
        return self._setup

    def initial_enemies(self) -> List[EnemyPart]:
        return [
            EnemyPart(
                part_id="gr_placeholder",
                name="GuildRaidPlaceholder",
                row=2,
                col=2,
                hp=1.0,
                max_hp=1.0,
                is_weak_point=True,
            )
        ]

    def validate_party(self, party: Sequence[UnitBuild]) -> List[Violation]:
        vs = super().validate_party(party)
        vs.append(
            Violation(
                turn=None,
                unit_id=None,
                rule_code="ADAPTER_STUB",
                message="GuildRaidAdapter 为骨架：等待 stage04 公会战模型接入",
            )
        )
        return vs
