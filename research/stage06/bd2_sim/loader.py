#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 06 数据加载：对接 stage03/characters.json。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from .config import RuleConfig
from .models import (
    Character,
    Costume,
    LevelRow,
    Names,
    PotentialSwitch,
    RangeInfo,
    SkillPotential,
    SpConflict,
    Summon,
    UnitBuild,
)

DEFAULT_STAGE03 = Path("/workspace/bd2/stage03/characters.json")
DEFAULT_STAGE01 = Path("/workspace/bd2/stage01/knowledge-base.json")
DEFAULT_STAGE02 = Path("/workspace/bd2/stage02/damage-model.json")


def _as_int(v: Any) -> Optional[int]:
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _parse_levels(raw_levels: Any, sp_by_level: List[Optional[int]], cd_by_level: List[Optional[int]]) -> List[LevelRow]:
    rows: List[LevelRow] = []
    if isinstance(raw_levels, list) and raw_levels:
        for item in raw_levels:
            if not isinstance(item, dict):
                continue
            enhance = int(item.get("enhance", len(rows)))
            rows.append(
                LevelRow(
                    enhance=enhance,
                    sp=_as_int(item.get("sp")),
                    cd=_as_int(item.get("cd")),
                    values=dict(item.get("values") or {}),
                )
            )
        rows.sort(key=lambda r: r.enhance)
        return rows
    # synthesize from parallel arrays
    n = max(len(sp_by_level), len(cd_by_level), 6)
    for i in range(min(n, 6)):
        rows.append(
            LevelRow(
                enhance=i,
                sp=sp_by_level[i] if i < len(sp_by_level) else None,
                cd=cd_by_level[i] if i < len(cd_by_level) else None,
                values={},
            )
        )
    return rows


def _parse_potential(raw: Any) -> List[SkillPotential]:
    out: List[SkillPotential] = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue
        switches = []
        for sw in item.get("switches") or []:
            if isinstance(sw, dict) and "target" in sw:
                switches.append(PotentialSwitch(target=str(sw["target"]), value=sw.get("value")))
        out.append(
            SkillPotential(
                slot=int(item.get("slot", len(out) + 1)),
                type=item.get("type"),
                text_cn=item.get("text_cn"),
                text_en=item.get("text_en"),
                switches=tuple(switches),
                range_code_if_any=item.get("range_code_if_any"),
            )
        )
    return out


def _parse_costume(character_id: str, raw: Dict[str, Any]) -> Costume:
    sp_by = [ _as_int(x) for x in (raw.get("sp_by_level") or []) ]
    cd_by = [ _as_int(x) for x in (raw.get("cd_by_level") or []) ]
    return Costume(
        costume_id=str(raw.get("costume_id") or raw.get("id") or ""),
        character_id=character_id,
        names=Names.from_obj(raw.get("names") or {}),
        sp_by_level=sp_by,
        cd_by_level=cd_by,
        levels=_parse_levels(raw.get("levels"), sp_by, cd_by),
        range=RangeInfo.from_obj(raw.get("range") or {}),
        effects=list(raw.get("effects") or []),
        skill_potential=_parse_potential(raw.get("skill_potential")),
        burst=raw.get("burst"),
        has_burst=bool(raw.get("has_burst")),
        hit_count_chain=raw.get("hit_count_chain"),
        sp_conflict=SpConflict.from_obj(raw.get("sp_conflict")),
        attack_type=raw.get("attack_type"),
        element=raw.get("element"),
        scale_attr=raw.get("scale_attr"),
        verification=raw.get("verification"),
        raw=raw,
    )


def _parse_character(raw: Dict[str, Any]) -> Character:
    cid = str(raw.get("character_id") or raw.get("id") or "")
    costumes = [_parse_costume(cid, ct) for ct in (raw.get("costumes") or []) if isinstance(ct, dict)]
    return Character(
        character_id=cid,
        names=Names.from_obj(raw.get("names") or {}),
        element=raw.get("element"),
        attack_type=raw.get("attack_type"),
        base_stats_max_level=dict(raw.get("base_stats_max_level") or {}),
        engraving=raw.get("engraving"),
        awakening=raw.get("awakening"),
        costumes=costumes,
        raw=raw,
    )


def _parse_summon(raw: Dict[str, Any]) -> Summon:
    names = Names(
        cn=raw.get("costume_cn") or raw.get("skill_name_cn"),
        tw=raw.get("costume_tw"),
        en=raw.get("costume_en") or raw.get("skill_name_en"),
    )
    return Summon(
        costume_id=raw.get("costume_id"),
        names=names,
        sp_lv0=raw.get("sp_lv0"),
        sp_lv5=raw.get("sp_lv5"),
        cd_lv0=raw.get("cd_lv0"),
        cd_lv5=raw.get("cd_lv5"),
        sp_cd_note=raw.get("sp_cd_note"),
        effects=list(raw.get("effects") or []),
        hit_count_chain=raw.get("hit_count_chain"),
        raw=raw,
    )


class DataRepository:
    """角色/服装/召唤物只读仓库。"""

    def __init__(
        self,
        characters: List[Character],
        summons: List[Summon],
        meta: Dict[str, Any],
        raw: Dict[str, Any],
        warnings: Optional[List[str]] = None,
    ):
        self.characters = characters
        self.summons = summons
        self.meta = meta
        self.raw = raw
        self.warnings = list(warnings or [])
        self._char_by_id = {c.character_id: c for c in characters}
        self._costume_index: Dict[str, Tuple[Character, Costume]] = {}
        for c in characters:
            for ct in c.costumes:
                if ct.costume_id:
                    self._costume_index[ct.costume_id] = (c, ct)

    @property
    def character_count(self) -> int:
        return len(self.characters)

    @property
    def costume_count(self) -> int:
        return sum(len(c.costumes) for c in self.characters)

    def get_character(self, key: str) -> Optional[Character]:
        if key in self._char_by_id:
            return self._char_by_id[key]
        for c in self.characters:
            if c.names.matches(key) or (c.raw.get("nickname") and str(c.raw["nickname"]).lower() == key.lower()):
                return c
        return None

    def get_costume(self, key: str) -> Optional[Tuple[Character, Costume]]:
        if key in self._costume_index:
            return self._costume_index[key]
        for c in self.characters:
            for ct in c.costumes:
                if ct.names.matches(key):
                    return c, ct
        return None

    def iter_sp_conflicts(self) -> List[Tuple[Character, Costume]]:
        return [(c, ct) for c in self.characters for ct in c.costumes if ct.sp_conflict]

    def symbolic_hit_counts(self) -> List[Dict[str, Any]]:
        """返回非纯整数段数（或 hit_count_chain 非 int）的显式列表，不猜测。"""
        found: List[Dict[str, Any]] = []
        for c in self.characters:
            for ct in c.costumes:
                issues = []
                hcc = ct.hit_count_chain
                if hcc is not None and not isinstance(hcc, int):
                    issues.append({"field": "hit_count_chain", "value": hcc})
                for e in ct.effects:
                    dmg = e.get("damage") if isinstance(e, dict) else None
                    if not isinstance(dmg, dict):
                        continue
                    hc = dmg.get("hit_count")
                    if hc is not None and not isinstance(hc, int):
                        issues.append({"field": "effects.damage.hit_count", "value": hc, "effect_key": e.get("key")})
                if issues:
                    found.append(
                        {
                            "character_id": c.character_id,
                            "costume_id": ct.costume_id,
                            "names": {"char": c.names.display(), "costume": ct.names.display()},
                            "issues": issues,
                        }
                    )
        return found


def load_characters_json(path: Union[str, Path] = DEFAULT_STAGE03) -> DataRepository:
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("characters.json root must be object")
    warnings: List[str] = []
    characters = [_parse_character(c) for c in (data.get("characters") or []) if isinstance(c, dict)]
    summons = [_parse_summon(s) for s in (data.get("summons") or []) if isinstance(s, dict)]
    meta = dict(data.get("meta") or {})
    # structural warnings (no fabrication)
    for s in summons:
        if s.sp_lv0 in (None, "") and s.sp_lv5 in (None, ""):
            warnings.append(f"summon:{s.names.display()}: missing SP/CD (see sp_cd_note)")
    return DataRepository(characters=characters, summons=summons, meta=meta, raw=data, warnings=warnings)


def load_optional_json(path: Union[str, Path]) -> Optional[Dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def resolve_sp_for_costume(
    costume: Costume,
    enhance: int,
    config: RuleConfig,
) -> Tuple[Optional[int], str, List[str]]:
    """按 sp_conflict_policy 解析 SP，返回 (sp, source_used, warnings)。"""
    warnings: List[str] = []
    if costume.sp_conflict:
        policy = config.sp_conflict_policy
        seq = costume.sp_conflict.bd2db if policy == "bd2db" else costume.sp_conflict.mira
        source = policy
        if enhance < 0 or enhance >= len(seq):
            warnings.append(f"sp_conflict:{costume.costume_id}: enhance {enhance} out of range for {policy}")
            sp = costume.level_row(enhance).sp
            return sp, f"{source}-fallback-levels", warnings
        sp = _as_int(seq[enhance])
        warnings.append(
            f"sp_conflict:{costume.costume_id}: using {policy} SP={sp} "
            f"(mira={list(costume.sp_conflict.mira)}, bd2db={list(costume.sp_conflict.bd2db)}; "
            f"status={costume.sp_conflict.status})"
        )
        return sp, source, warnings

    row = costume.level_row(enhance)
    if row.sp is not None:
        return row.sp, "levels", warnings
    if enhance < len(costume.sp_by_level):
        return costume.sp_by_level[enhance], "sp_by_level", warnings
    warnings.append(f"missing SP for {costume.costume_id} +{enhance}")
    return None, "missing", warnings


def resolve_cd_for_costume(costume: Costume, enhance: int) -> Optional[int]:
    row = costume.level_row(enhance)
    if row.cd is not None:
        return row.cd
    if enhance < len(costume.cd_by_level):
        return costume.cd_by_level[enhance]
    return None


def apply_potential_to_values(
    base_values: Dict[str, Any],
    potentials: Sequence[SkillPotential],
    enabled_slots: Sequence[int],
) -> Tuple[Dict[str, Any], List[str]]:
    """应用已启用潜能开关。对未知/非数值目标保留警告，不编造。"""
    values = dict(base_values)
    warnings: List[str] = []
    enabled = set(enabled_slots)
    for pot in potentials:
        if pot.slot not in enabled:
            continue
        for sw in pot.switches:
            target = sw.target
            if target not in values:
                warnings.append(f"potential slot {pot.slot}: target {target} not in level values")
                # still record overlay key
                values[f"__potential__{target}"] = sw.value
                continue
            try:
                base = float(values[target])
                # 多数潜能是「增加 N%」加到 VALUE 上（相对技能文案）
                values[target] = str(base + float(sw.value))
            except (TypeError, ValueError):
                warnings.append(f"potential slot {pot.slot}: non-numeric value for {target}={values[target]}")
                values[f"__potential_raw__{target}"] = sw.value
    return values, warnings


def instantiate_build_stats(repo: DataRepository, build: UnitBuild) -> Dict[str, Any]:
    """从角色基础面板填充未显式指定的 atk/matk/hp（仍非毕业装）。"""
    ch = repo.get_character(build.character_id)
    if ch is None:
        raise KeyError(f"character not found: {build.character_id}")
    stats = dict(ch.base_stats_max_level or {})
    # normalize keys
    def pick(*keys: str) -> Optional[float]:
        for k in keys:
            if k in stats and stats[k] is not None:
                try:
                    return float(stats[k])
                except (TypeError, ValueError):
                    pass
        return None

    atk = build.atk if build.atk is not None else pick("atk", "ATK", "attack")
    matk = build.matk if build.matk is not None else pick("matk", "MATK", "magic_attack")
    hp = build.hp if build.hp is not None else pick("hp", "HP")
    return {"atk": atk, "matk": matk, "hp": hp, "character": ch}
