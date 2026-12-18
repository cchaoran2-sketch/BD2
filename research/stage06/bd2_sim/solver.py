#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分层剪枝排轴求解器（初版原型）。"""

from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .config import RuleConfig
from .gameplay import GameplayAdapter, GenericSandboxAdapter
from .loader import DataRepository, resolve_cd_for_costume, resolve_sp_for_costume
from .models import ActionPlan, RotationPlan, TurnPlan, UnitBuild
from .simulator import CombatSimulator
from .validator import LegalityValidator


@dataclass
class SolverConfig:
    max_turns: int = 3
    beam_width: int = 20
    top_k: int = 5
    exact_search: bool = False
    use_role_ordering: bool = True
    target_cell: str = "2-2"
    target_part_id: Optional[str] = "boss_core"
    max_actions_per_turn: Optional[int] = None  # default: all units
    time_limit_ms: int = 5000


@dataclass
class SolverStats:
    nodes_expanded: int = 0
    pruned_legality: int = 0
    pruned_heuristic: int = 0
    pruned_beam: int = 0
    elapsed_ms: float = 0.0


@dataclass
class SolverResult:
    plans: List[RotationPlan]
    scores: List[float]
    traces: List[Any]
    stats: SolverStats
    best_score: float = 0.0


@dataclass
class _Node:
    turn_index: int
    sp: int
    pending: int
    cds: Dict[Tuple[str, str], int]  # (unit, costume) -> cd
    actions_so_far: List[TurnPlan]
    cumulative_damage: float
    upper_bound: float = 0.0


class RotationSolver:
    def __init__(
        self,
        repo: DataRepository,
        party: Sequence[UnitBuild],
        config: Optional[RuleConfig] = None,
        adapter: Optional[GameplayAdapter] = None,
        solver_config: Optional[SolverConfig] = None,
    ):
        self.repo = repo
        self.party = list(party)
        self.config = config or RuleConfig.default_botan()
        self.adapter = adapter or GenericSandboxAdapter(max_turns=solver_config.max_turns if solver_config else 3)
        self.solver_config = solver_config or SolverConfig()
        self.sim = CombatSimulator(repo, self.config, self.adapter)
        self.validator = LegalityValidator(repo, self.config, self.adapter)

    def _role_key(self, build: UnitBuild) -> Tuple[int, str]:
        """Layer 2: buffers/debuffers before multi-hit DPS before others."""
        pair = self.repo.get_costume(build.costume_id)
        if not pair:
            return (9, build.resolved_unit_id())
        _, ct = pair
        tags = set(ct.raw.get("effect_tags") or [])
        syn = set(ct.raw.get("synergy_tags") or [])
        if any(t in tags or t in syn for t in ("攻擊力增益", "輔助", "脆弱", "防御降低", "减防")):
            return (0, build.resolved_unit_id())
        # chainers / multi-hit
        hc = None
        for e in ct.effects:
            if isinstance(e, dict) and isinstance((e.get("damage") or {}).get("hit_count"), int):
                hc = e["damage"]["hit_count"]
                break
        if hc and hc >= 3:
            return (1, build.resolved_unit_id())
        return (2, build.resolved_unit_id())

    def _ordered_party(self) -> List[UnitBuild]:
        if not self.solver_config.use_role_ordering:
            return list(self.party)
        return sorted(self.party, key=self._role_key)

    def _estimate_action_damage(self, build: UnitBuild) -> float:
        """粗上界：scale * skill_pct * hits，忽略防御。"""
        pair = self.repo.get_costume(build.costume_id)
        if not pair:
            return 0.0
        ch, ct = pair
        stats = ch.base_stats_max_level or {}
        atk = float(build.atk if build.atk is not None else stats.get("atk") or stats.get("ATK") or 0)
        row = ct.level_row(build.enhance)
        try:
            pct = float(row.values.get("VALUE1") or 0) / 100.0
        except (TypeError, ValueError):
            pct = 1.0
        hits = 1
        for e in ct.effects:
            if isinstance(e, dict) and isinstance((e.get("damage") or {}).get("hit_count"), int):
                hits = e["damage"]["hit_count"]
                break
        return atk * pct * hits * 1.5  # loose multiplier headroom

    def solve(self) -> SolverResult:
        t0 = time.perf_counter()
        sc = self.solver_config
        stats = SolverStats()
        setup = self.adapter.setup()
        party = self._ordered_party()
        per_action_ub = {b.resolved_unit_id(): self._estimate_action_damage(b) for b in party}
        global_ub_per_turn = sum(per_action_ub.values())

        start = _Node(
            turn_index=1,
            sp=setup.starting_sp,
            pending=0,
            cds={},
            actions_so_far=[],
            cumulative_damage=0.0,
            upper_bound=global_ub_per_turn * sc.max_turns,
        )
        beam: List[_Node] = [start]
        completed: List[_Node] = []

        while beam:
            if (time.perf_counter() - t0) * 1000 > sc.time_limit_ms:
                break
            nxt: List[_Node] = []
            for node in beam:
                if node.turn_index > sc.max_turns:
                    completed.append(node)
                    continue
                # SP credit
                sp = node.sp + node.pending
                pending = 0
                if self.config.sp_recovered_same_turn_usable:
                    sp += setup.sp_regen_per_turn
                else:
                    pending = setup.sp_regen_per_turn
                if self.config.sp_overflow_lost:
                    sp = min(sp, setup.sp_cap)

                candidates = self._turn_candidates(party, node, sp, sc)
                if not candidates:
                    stats.pruned_legality += 1
                    continue
                for actions, sp_left, cds_next, est_dmg in candidates:
                    stats.nodes_expanded += 1
                    turns = list(node.actions_so_far) + [
                        TurnPlan(turn_index=node.turn_index, actions=tuple(actions))
                    ]
                    remain = sc.max_turns - node.turn_index
                    ub = node.cumulative_damage + est_dmg + remain * global_ub_per_turn
                    child = _Node(
                        turn_index=node.turn_index + 1,
                        sp=sp_left,
                        pending=pending,
                        cds=cds_next,
                        actions_so_far=turns,
                        cumulative_damage=node.cumulative_damage + est_dmg,
                        upper_bound=ub,
                    )
                    if child.turn_index > sc.max_turns:
                        completed.append(child)
                    else:
                        nxt.append(child)

            if sc.exact_search:
                beam = nxt
            else:
                nxt.sort(key=lambda n: (-n.upper_bound, -n.cumulative_damage))
                if len(nxt) > sc.beam_width:
                    stats.pruned_beam += len(nxt) - sc.beam_width
                    nxt = nxt[: sc.beam_width]
                beam = nxt

        # evaluate completed with real simulator + validator
        scored: List[Tuple[float, RotationPlan, Any]] = []
        for node in completed:
            plan = RotationPlan(turns=tuple(node.actions_so_far), party=tuple(self.party), label="solver")
            vr = self.validator.validate(plan)
            if not vr.valid:
                stats.pruned_legality += 1
                continue
            sim = self.sim.simulate(plan)
            score = float(sum(sim.per_turn_damage))
            scored.append((score, plan, sim))

        # also keep beam leftovers as partial? skip
        scored.sort(key=lambda x: -x[0])
        top = scored[: sc.top_k]
        stats.elapsed_ms = (time.perf_counter() - t0) * 1000
        return SolverResult(
            plans=[p for _, p, _ in top],
            scores=[s for s, _, _ in top],
            traces=[t for _, _, t in top],
            stats=stats,
            best_score=top[0][0] if top else 0.0,
        )

    def _turn_candidates(
        self,
        party: List[UnitBuild],
        node: _Node,
        sp: int,
        sc: SolverConfig,
    ) -> List[Tuple[List[ActionPlan], int, Dict[Tuple[str, str], int], float]]:
        """Enumerate legal subsets/orderings for one turn (small party)."""
        max_n = sc.max_actions_per_turn or len(party)
        units = party[:max_n]
        # For each unit: skill if affordable & off CD, else skip/basic
        options_per_unit: List[List[Tuple[ActionPlan, int, Optional[Tuple[str, str, int]], float]]] = []
        for b in units:
            uid = b.resolved_unit_id()
            cid = b.costume_id
            pair = self.repo.get_costume(cid)
            opts = []
            # skip always legal
            opts.append((ActionPlan(unit_id=uid, costume_id=cid, skip=True), 0, None, 0.0))
            if pair:
                _, ct = pair
                cost, _, _ = resolve_sp_for_costume(ct, b.enhance, self.config)
                cd_left = node.cds.get((uid, cid), 0)
                if cost is not None and cd_left <= 0:
                    cd = resolve_cd_for_costume(ct, b.enhance) or 0
                    est = self._estimate_action_damage(b)
                    opts.append(
                        (
                            ActionPlan(
                                unit_id=uid,
                                costume_id=cid,
                                target_cell=sc.target_cell,
                                target_part_id=sc.target_part_id,
                            ),
                            cost,
                            (uid, cid, cd),
                            est,
                        )
                    )
                # basic attack free
                opts.append(
                    (
                        ActionPlan(
                            unit_id=uid,
                            costume_id=cid,
                            is_basic_attack=True,
                            target_cell=sc.target_cell,
                            target_part_id=sc.target_part_id,
                        ),
                        0,
                        None,
                        self._estimate_action_damage(b) * 0.2,
                    )
                )
            options_per_unit.append(opts)

        results = []
        # product can explode; if exact and large, rely on beam of unit orderings only
        if sc.exact_search and len(units) <= 4:
            for combo in itertools.product(*options_per_unit):
                actions = []
                sp_left = sp
                cds = dict(node.cds)
                est = 0.0
                legal = True
                for action, cost, cdset, e in combo:
                    if action.skip:
                        continue
                    if sp_left < cost:
                        legal = False
                        break
                    sp_left -= cost
                    actions.append(action)
                    est += e
                    if cdset:
                        u, c, cd = cdset
                        cds[(u, c)] = cd
                if not legal:
                    continue
                # tick cds after turn
                cds2 = {k: max(0, v - 1) for k, v in cds.items()}
                results.append((actions, sp_left, cds2, est))
        else:
            # heuristic: all ready skills in role order if affordable, else mix
            actions = []
            sp_left = sp
            cds = dict(node.cds)
            est = 0.0
            for opts in options_per_unit:
                # prefer skill (highest est among affordable)
                affordable = [o for o in opts if (not o[0].skip) and sp_left >= o[1]]
                if not affordable:
                    continue
                affordable.sort(key=lambda o: -o[3])
                action, cost, cdset, e = affordable[0]
                sp_left -= cost
                actions.append(action)
                est += e
                if cdset:
                    u, c, cd = cdset
                    cds[(u, c)] = cd
            cds2 = {k: max(0, v - 1) for k, v in cds.items()}
            results.append((actions, sp_left, cds2, est))
            # also a "all basic" baseline branch
            basics = []
            for b in units:
                basics.append(
                    ActionPlan(
                        unit_id=b.resolved_unit_id(),
                        costume_id=b.costume_id,
                        is_basic_attack=True,
                        target_cell=sc.target_cell,
                        target_part_id=sc.target_part_id,
                    )
                )
            results.append((basics, sp, {k: max(0, v - 1) for k, v in node.cds.items()}, sum(self._estimate_action_damage(b) for b in units) * 0.2))
        return results
