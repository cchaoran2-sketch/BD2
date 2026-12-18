#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立合法性校验器：可与模拟器并行，不依赖模拟副作用。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .config import RuleConfig
from .gameplay import GameplayAdapter, GenericSandboxAdapter
from .loader import DataRepository, resolve_cd_for_costume, resolve_sp_for_costume
from .models import (
    ActionPlan,
    RotationPlan,
    TurnPlan,
    UnitBuild,
    ValidationResult,
    Violation,
)
from .range_util import hits_for_range, parse_cell


@dataclass
class _ShadowUnit:
    unit_id: str
    character_id: str
    owned_costumes: Set[str]
    enhance: Dict[str, int]  # costume -> enhance (simplified: build.enhance for active)
    build: UnitBuild
    cds: Dict[str, int] = field(default_factory=dict)


class LegalityValidator:
    def __init__(
        self,
        repo: DataRepository,
        config: Optional[RuleConfig] = None,
        adapter: Optional[GameplayAdapter] = None,
    ):
        self.repo = repo
        self.config = config or RuleConfig.default_botan()
        self.adapter = adapter or GenericSandboxAdapter()

    def validate(self, rotation: RotationPlan) -> ValidationResult:
        violations: List[Violation] = []
        setup = self.adapter.setup()

        # party
        violations.extend(self.adapter.validate_party(rotation.party))
        # stub adapters intentionally emit ADAPTER_STUB — filter for sandbox / exact mode
        if self.adapter.name in ("fiend_hunt", "guild_raid"):
            # keep stubs as soft warnings: convert valid gate only on hard rules
            pass

        if len(rotation.turns) > setup.max_turns:
            violations.append(
                Violation(None, None, "TURN_LIMIT", f"plan turns {len(rotation.turns)} > max {setup.max_turns}")
            )

        shadows: Dict[str, _ShadowUnit] = {}
        for b in rotation.party:
            ch = self.repo.get_character(b.character_id)
            if ch is None:
                violations.append(Violation(None, b.resolved_unit_id(), "CHAR_MISSING", f"character {b.character_id} not found"))
                continue
            owned = {ct.costume_id for ct in ch.costumes}
            if b.costume_id not in owned:
                violations.append(
                    Violation(None, b.resolved_unit_id(), "COSTUME_NOT_OWNED", f"{b.costume_id} not on {b.character_id}")
                )
            shadows[b.resolved_unit_id()] = _ShadowUnit(
                unit_id=b.resolved_unit_id(),
                character_id=b.character_id,
                owned_costumes=owned,
                enhance={b.costume_id: b.enhance},
                build=b,
            )

        sp = setup.starting_sp
        pending = 0
        sp_cap = setup.sp_cap

        for turn in rotation.turns:
            # formation / reposition before enemy turn forbidden
            if turn.formation is not None and not self.config.reposition_before_enemy_turn:
                # formation change at player turn start is OK; flag if marked as pre-enemy
                if turn.formation and any(False for _ in ()):
                    pass
            # We treat explicit flag in extras later; default: formation only allowed at player planning (OK).
            # Separate rule: cannot reposition *between* player end and enemy — represented if plan sets
            # flags.get("reposition_before_enemy")
            # (kept simple)

            # credit pending
            if pending:
                sp += pending
                pending = 0
            regen = setup.sp_regen_per_turn
            if regen:
                if self.config.sp_recovered_same_turn_usable:
                    sp += regen
                else:
                    pending += regen
            if self.config.sp_overflow_lost and sp > sp_cap:
                sp = sp_cap

            seen_units: Set[str] = set()
            for action in turn.actions:
                violations.extend(self._validate_action(turn, action, shadows, sp_cap))
                # spend SP / CD shadow update
                if action.skip:
                    continue
                uid = action.unit_id
                if uid in seen_units:
                    violations.append(
                        Violation(turn.turn_index, uid, "MULTI_ACTION", "unit already acted this turn")
                    )
                seen_units.add(uid)
                sh = shadows.get(uid)
                if sh is None:
                    violations.append(Violation(turn.turn_index, uid, "UNIT_NOT_IN_PARTY", "unit not in party"))
                    continue

                if action.is_basic_attack:
                    cost = 0
                    cid = action.costume_id or sh.build.costume_id
                else:
                    cid = action.costume_id or sh.build.costume_id
                    pair = self.repo.get_costume(cid)
                    if pair is None:
                        violations.append(Violation(turn.turn_index, uid, "COSTUME_MISSING", f"unknown costume {cid}"))
                        continue
                    _, costume = pair
                    if cid not in sh.owned_costumes:
                        violations.append(Violation(turn.turn_index, uid, "COSTUME_NOT_OWNED", f"{cid} not owned"))
                    cost, _, _ = resolve_sp_for_costume(costume, sh.build.enhance, self.config)
                    if cost is None:
                        violations.append(Violation(turn.turn_index, uid, "SP_UNRESOLVED", f"SP missing for {cid}"))
                        cost = 0
                    # CD check
                    if sh.cds.get(cid, 0) > 0:
                        violations.append(
                            Violation(
                                turn.turn_index,
                                uid,
                                "CD_ACTIVE",
                                f"{cid} still on CD={sh.cds[cid]}",
                            )
                        )
                    cd = resolve_cd_for_costume(costume, sh.build.enhance) or 0
                    if action.is_preemptive and self.config.preemptive_enters_cd:
                        sh.cds[cid] = max(sh.cds.get(cid, 0), cd)
                    else:
                        sh.cds[cid] = max(sh.cds.get(cid, 0), cd)

                if sp < cost:
                    violations.append(
                        Violation(
                            turn.turn_index,
                            uid,
                            "SP_DEFICIT",
                            f"need {cost} SP but only {sp} available (pending={pending} not usable)",
                            data={"sp": sp, "pending": pending, "cost": cost},
                        )
                    )
                else:
                    sp -= cost

                # same-turn SP misuse: if someone tries to spend more than starting+credited without pending
                # covered by pending separation.

                # target / range
                if action.target_cell:
                    try:
                        r, c = parse_cell(action.target_cell)
                        if not (1 <= r <= setup.enemy_rows and 1 <= c <= setup.enemy_cols):
                            violations.append(
                                Violation(turn.turn_index, uid, "TARGET_OOB", f"target {action.target_cell} out of board")
                            )
                    except ValueError:
                        violations.append(
                            Violation(turn.turn_index, uid, "TARGET_INVALID", f"bad target_cell {action.target_cell}")
                        )
                    pair = self.repo.get_costume(action.costume_id or sh.build.costume_id)
                    if pair and action.target_cell:
                        _, costume = pair
                        hits = hits_for_range(
                            costume.range,
                            action.target_cell,
                            use_variant=sh.build.use_range_variant,
                            board_rows=setup.enemy_rows,
                            board_cols=setup.enemy_cols,
                        )
                        if not hits and not action.is_basic_attack:
                            violations.append(
                                Violation(
                                    turn.turn_index,
                                    uid,
                                    "RANGE_EMPTY",
                                    f"range projection empty for aim {action.target_cell}",
                                )
                            )

            # tick CD at turn end
            for sh in shadows.values():
                for cid in list(sh.cds.keys()):
                    if sh.cds[cid] > 0:
                        sh.cds[cid] -= 1

            # illegal reposition before enemy turn marker
            extras = getattr(turn, "extras", None)
            # TurnPlan has no extras; check formation misuse via convention: if formation provided
            # with a sentinel unit id "__before_enemy__"
            if turn.formation:
                for item in turn.formation:
                    if item and item[0] == "__before_enemy__" and not self.config.reposition_before_enemy_turn:
                        violations.append(
                            Violation(
                                turn.turn_index,
                                None,
                                "REPOSITION_BEFORE_ENEMY",
                                "cannot adjust formation before enemy turn",
                            )
                        )

        hard = [v for v in violations if v.rule_code != "ADAPTER_STUB"]
        return ValidationResult(valid=len(hard) == 0, violations=violations)

    def _validate_action(
        self,
        turn: TurnPlan,
        action: ActionPlan,
        shadows: Dict[str, _ShadowUnit],
        sp_cap: int,
    ) -> List[Violation]:
        out: List[Violation] = []
        if action.unit_id not in shadows and not action.skip:
            out.append(Violation(turn.turn_index, action.unit_id, "UNIT_NOT_IN_PARTY", "unit not in party"))
        return out
