#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 06 领域模型：角色/服装/构筑/战斗状态骨架。"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union


JsonDict = Dict[str, Any]


@dataclass(frozen=True)
class Names:
    cn: Optional[str] = None
    tw: Optional[str] = None
    en: Optional[str] = None
    ja: Optional[str] = None
    ko: Optional[str] = None

    @classmethod
    def from_obj(cls, obj: Any) -> "Names":
        if not isinstance(obj, dict):
            return cls(cn=str(obj) if obj else None)
        return cls(
            cn=obj.get("cn") or obj.get("name_cn"),
            tw=obj.get("tw") or obj.get("name_tw"),
            en=obj.get("en") or obj.get("name_en"),
            ja=obj.get("ja") or obj.get("name_ja"),
            ko=obj.get("ko") or obj.get("name_kr") or obj.get("name_ko"),
        )

    def matches(self, query: str) -> bool:
        q = query.strip().lower()
        for v in (self.cn, self.tw, self.en, self.ja, self.ko):
            if v and v.lower() == q:
                return True
        return False

    def display(self) -> str:
        return self.cn or self.en or self.tw or self.ko or self.ja or "?"


@dataclass(frozen=True)
class MiraPattern:
    raw: Optional[str] = None
    grid: Optional[str] = None  # e.g. "3x3"
    cells: Optional[str] = None
    target_cell: Optional[str] = None
    element: Optional[str] = None
    cells_expanded: Tuple[str, ...] = ()

    @classmethod
    def from_obj(cls, obj: Any) -> Optional["MiraPattern"]:
        if not isinstance(obj, dict):
            return None
        expanded = obj.get("cells_expanded") or []
        if isinstance(expanded, str):
            expanded = [c.strip() for c in expanded.split(",") if c.strip()]
        return cls(
            raw=obj.get("raw"),
            grid=obj.get("grid"),
            cells=obj.get("cells"),
            target_cell=obj.get("target_cell") or obj.get("targetcell"),
            element=obj.get("element"),
            cells_expanded=tuple(expanded),
        )


@dataclass(frozen=True)
class RangeInfo:
    code: Optional[str] = None
    mira_base: Optional[MiraPattern] = None
    mira_variant: Optional[MiraPattern] = None
    mira_kind: Optional[str] = None
    note: Optional[str] = None
    verification: Optional[str] = None
    raw: Any = None

    @classmethod
    def from_obj(cls, obj: Any) -> "RangeInfo":
        if not isinstance(obj, dict):
            return cls(code=str(obj) if obj else None, raw=obj)
        mira = obj.get("mira") or {}
        base = MiraPattern.from_obj(mira.get("base") if isinstance(mira, dict) else None)
        variant = MiraPattern.from_obj(mira.get("variant") if isinstance(mira, dict) else None)
        # some costumes store mira pattern flat
        if base is None and ("cells" in obj or "grid" in obj or "target_cell" in obj):
            base = MiraPattern.from_obj(obj)
        return cls(
            code=obj.get("code"),
            mira_base=base,
            mira_variant=variant,
            mira_kind=(mira.get("kind") if isinstance(mira, dict) else None),
            note=obj.get("note") or (mira.get("note") if isinstance(mira, dict) else None),
            verification=obj.get("verification"),
            raw=obj,
        )

    def active_pattern(self, use_variant: bool = False) -> Optional[MiraPattern]:
        if use_variant and self.mira_variant is not None:
            return self.mira_variant
        return self.mira_base or self.mira_variant


@dataclass(frozen=True)
class LevelRow:
    enhance: int
    sp: Optional[int]
    cd: Optional[int]
    values: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PotentialSwitch:
    target: str
    value: Any


@dataclass(frozen=True)
class SkillPotential:
    slot: int
    type: Optional[str]
    text_cn: Optional[str] = None
    text_en: Optional[str] = None
    switches: Tuple[PotentialSwitch, ...] = ()
    range_code_if_any: Optional[str] = None


@dataclass(frozen=True)
class SpConflict:
    mira: Tuple[str, ...]
    bd2db: Tuple[str, ...]
    status: Optional[str] = None
    note: Optional[str] = None

    @classmethod
    def from_obj(cls, obj: Any) -> Optional["SpConflict"]:
        if not isinstance(obj, dict):
            return None
        def tup(x: Any) -> Tuple[str, ...]:
            if x is None:
                return ()
            return tuple(str(i) for i in x)
        return cls(
            mira=tup(obj.get("mira")),
            bd2db=tup(obj.get("bd2db")),
            status=obj.get("status"),
            note=obj.get("note"),
        )


@dataclass
class Costume:
    costume_id: str
    character_id: str
    names: Names
    sp_by_level: List[Optional[int]]
    cd_by_level: List[Optional[int]]
    levels: List[LevelRow]
    range: RangeInfo
    effects: List[JsonDict]
    skill_potential: List[SkillPotential]
    burst: Any
    has_burst: bool
    hit_count_chain: Any
    sp_conflict: Optional[SpConflict]
    attack_type: Optional[str]
    element: Optional[str]
    scale_attr: Optional[str]
    verification: Any
    raw: JsonDict = field(default_factory=dict, repr=False)

    def level_row(self, enhance: int) -> LevelRow:
        if enhance < 0 or enhance > 5:
            raise ValueError(f"enhance must be 0..5, got {enhance}")
        for row in self.levels:
            if row.enhance == enhance:
                return row
        # fallback from parallel arrays
        sp = self.sp_by_level[enhance] if enhance < len(self.sp_by_level) else None
        cd = self.cd_by_level[enhance] if enhance < len(self.cd_by_level) else None
        return LevelRow(enhance=enhance, sp=sp, cd=cd, values={})


@dataclass
class Character:
    character_id: str
    names: Names
    element: Optional[str]
    attack_type: Optional[str]
    base_stats_max_level: JsonDict
    engraving: Any
    awakening: Any
    costumes: List[Costume]
    raw: JsonDict = field(default_factory=dict, repr=False)


@dataclass
class Summon:
    costume_id: Optional[str]
    names: Names
    sp_lv0: Any
    sp_lv5: Any
    cd_lv0: Any
    cd_lv5: Any
    sp_cd_note: Optional[str]
    effects: List[JsonDict]
    hit_count_chain: Any
    raw: JsonDict = field(default_factory=dict, repr=False)


@dataclass
class UnitBuild:
    """显式构筑：不默认 +5 / 不编造毕业装。"""

    character_id: str
    costume_id: str
    enhance: int = 0  # +0..+5
    enabled_potential_slots: Tuple[int, ...] = ()
    use_range_variant: bool = False
    burst_tier: int = 0
    # 显式面板；缺省时用角色 base_stats_max_level（仍非毕业装）
    atk: Optional[float] = None
    matk: Optional[float] = None
    hp: Optional[float] = None
    crit_rate: float = 0.0
    crit_damage: float = 0.5  # 加法项，0.5 = +50%
    position: Optional[Tuple[int, int]] = None  # 1-index row,col on 3x3
    unit_id: Optional[str] = None  # 战斗内唯一 id；默认 character_id

    def resolved_unit_id(self) -> str:
        return self.unit_id or self.character_id


class DamageType(str, Enum):
    NORMAL = "normal"
    FIXED = "fixed"
    PURE = "pure"
    CONSUMED = "consumed"
    DOT = "dot"
    COLLISION = "collision"
    KNOCKBACK_FLAT = "knockback_flat1"


@dataclass
class HitResult:
    damage: float
    is_crit: bool
    chains_before: int
    factors: Dict[str, float] = field(default_factory=dict)
    notes: Tuple[str, ...] = ()


@dataclass
class MultiHitResult:
    hits: List[HitResult]
    total_damage: float
    chains_after: int


# ----- 战斗状态 -----

@dataclass
class StatusEffect:
    effect_id: str
    kind: str  # buff / debuff / dot / shield / energy_guard ...
    source_costume_id: Optional[str]
    source_unit_id: Optional[str]
    remaining_turns: int
    payload: JsonDict = field(default_factory=dict)
    stack_group_key: Optional[str] = None


@dataclass
class UnitState:
    unit_id: str
    character_id: str
    active_costume_id: str
    build: UnitBuild
    row: int
    col: int
    hp: float
    max_hp: float
    atk: float
    matk: float
    crit_rate: float
    crit_damage: float
    alive: bool = True
    costume_cds: Dict[str, int] = field(default_factory=dict)  # costume_id -> remaining cd
    statuses: List[StatusEffect] = field(default_factory=list)
    acted_this_turn: bool = False


@dataclass
class EnemyPart:
    part_id: str
    name: str
    row: int
    col: int
    hp: float
    max_hp: float
    def_pct: float = 0.0
    mres_pct: float = 0.0
    element: Optional[str] = None
    is_weak_point: bool = False
    shared_hp_pool: Optional[str] = None
    statuses: List[StatusEffect] = field(default_factory=list)
    energy_guard: float = 0.0
    damage_reductions: List[float] = field(default_factory=list)
    alive: bool = True


@dataclass
class CombatEvent:
    turn: int
    phase: str
    kind: str
    message: str
    data: JsonDict = field(default_factory=dict)


@dataclass
class BattleState:
    turn: int
    phase: str  # player_start / player_action / enemy / turn_end
    sp: int
    pending_sp: int
    sp_cap: int
    units: List[UnitState]
    enemies: List[EnemyPart]
    chain: int = 0
    weakness_chain: int = 0
    cumulative_damage: float = 0.0
    event_log: List[CombatEvent] = field(default_factory=list)
    flags: JsonDict = field(default_factory=dict)

    def clone(self) -> "BattleState":
        import copy
        return copy.deepcopy(self)

    def find_unit(self, unit_id: str) -> Optional[UnitState]:
        for u in self.units:
            if u.unit_id == unit_id:
                return u
        return None

    def find_enemy(self, part_id: str) -> Optional[EnemyPart]:
        for e in self.enemies:
            if e.part_id == part_id:
                return e
        return None


@dataclass(frozen=True)
class ActionPlan:
    """单次行动：某单位使用某服装打某目标格（或普攻）。"""

    unit_id: str
    costume_id: Optional[str]  # None = 基本攻击 / 跳过技能
    target_cell: Optional[str] = None  # "row-col" 1-index
    target_part_id: Optional[str] = None
    is_basic_attack: bool = False
    is_preemptive: bool = False
    skip: bool = False


@dataclass(frozen=True)
class TurnPlan:
    turn_index: int  # 1-based
    actions: Tuple[ActionPlan, ...]
    # 可选：玩家回合内站位调整（默认规则禁止敌方回合前调位）
    formation: Optional[Tuple[Tuple[str, int, int], ...]] = None


@dataclass(frozen=True)
class RotationPlan:
    turns: Tuple[TurnPlan, ...]
    party: Tuple[UnitBuild, ...]
    label: str = ""


@dataclass
class Violation:
    turn: Optional[int]
    unit_id: Optional[str]
    rule_code: str
    message: str
    data: JsonDict = field(default_factory=dict)


@dataclass
class ValidationResult:
    valid: bool
    violations: List[Violation] = field(default_factory=list)
