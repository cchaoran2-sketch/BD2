#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""事件驱动确定性战斗模拟器。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .config import RuleConfig
from .damage import HitInput, calc_hit, calc_multi_hit, guaranteed_crit_by_weakness_chain
from .gameplay import GameplayAdapter, GenericSandboxAdapter
from .loader import (
    DataRepository,
    apply_potential_to_values,
    instantiate_build_stats,
    resolve_cd_for_costume,
    resolve_sp_for_costume,
)
from .models import (
    ActionPlan,
    BattleState,
    CombatEvent,
    Costume,
    DamageType,
    EnemyPart,
    RotationPlan,
    StatusEffect,
    TurnPlan,
    UnitBuild,
    UnitState,
)
from .range_util import format_cell, hits_for_range, parse_cell


def _stat_number(stats: Dict[str, Any], *keys: str, default: float = 0.0) -> float:
    for k in keys:
        if k in stats and stats[k] is not None:
            try:
                return float(stats[k])
            except (TypeError, ValueError):
                pass
    return default


@dataclass
class SimResult:
    final_state: BattleState
    per_turn_damage: List[float]
    ok: bool
    messages: List[str] = field(default_factory=list)


class CombatSimulator:
    def __init__(
        self,
        repo: DataRepository,
        config: Optional[RuleConfig] = None,
        adapter: Optional[GameplayAdapter] = None,
    ):
        self.repo = repo
        self.config = config or RuleConfig.default_botan()
        self.adapter = adapter or GenericSandboxAdapter()

    def _emit(self, state: BattleState, kind: str, message: str, **data: Any) -> None:
        state.event_log.append(
            CombatEvent(turn=state.turn, phase=state.phase, kind=kind, message=message, data=data)
        )

    def build_initial_state(self, party: Sequence[UnitBuild]) -> BattleState:
        setup = self.adapter.setup()
        units: List[UnitState] = []
        for i, build in enumerate(party):
            ch = self.repo.get_character(build.character_id)
            if ch is None:
                raise KeyError(f"character not found: {build.character_id}")
            pair = self.repo.get_costume(build.costume_id)
            if pair is None:
                raise KeyError(f"costume not found: {build.costume_id}")
            _, costume = pair
            stats = instantiate_build_stats(self.repo, build)
            row, col = build.position or (1 + i // 3, 1 + i % 3)
            hp = float(stats["hp"] or 10000)
            unit = UnitState(
                unit_id=build.resolved_unit_id(),
                character_id=build.character_id,
                active_costume_id=build.costume_id,
                build=build,
                row=row,
                col=col,
                hp=hp,
                max_hp=hp,
                atk=float(stats["atk"] or 0),
                matk=float(stats["matk"] or 0),
                crit_rate=build.crit_rate,
                crit_damage=build.crit_damage,
                costume_cds={},
                statuses=[],
            )
            units.append(unit)

        state = BattleState(
            turn=1,
            phase="player_start",
            sp=setup.starting_sp,
            pending_sp=0,
            sp_cap=setup.sp_cap,
            units=units,
            enemies=self.adapter.initial_enemies(),
            chain=0,
            weakness_chain=0,
            cumulative_damage=0.0,
            event_log=[],
        )
        self._emit(state, "battle_start", "battle initialized", sp=state.sp, units=len(units))
        return state

    def _credit_pending_sp(self, state: BattleState) -> None:
        """玩家回合开始：入账上回合 pending_sp，再发本回合回复到 pending 或直接入账视规则。"""
        cfg = self.config
        setup = self.adapter.setup()
        if state.pending_sp:
            state.sp += state.pending_sp
            self._emit(state, "sp_credit", f"credit pending_sp={state.pending_sp}", pending=state.pending_sp)
            state.pending_sp = 0
        # 本回合固定回复：按规则不可在同回合使用 -> 进 pending；若配置允许则直接入账
        regen = setup.sp_regen_per_turn
        if regen:
            if cfg.sp_recovered_same_turn_usable:
                state.sp += regen
                self._emit(state, "sp_regen", f"regen {regen} (same-turn usable)", regen=regen)
            else:
                state.pending_sp += regen
                self._emit(state, "sp_regen_pending", f"regen {regen} -> pending", regen=regen)
        if cfg.sp_overflow_lost and state.sp > state.sp_cap:
            lost = state.sp - state.sp_cap
            state.sp = state.sp_cap
            self._emit(state, "sp_overflow", f"lost {lost} SP over cap", lost=lost)
        # pending 也受 cap？按「入账时截断」：此处仅截断当前可用 SP

    def _tick_cds_and_statuses_end(self, state: BattleState) -> None:
        for u in state.units:
            for cid in list(u.costume_cds.keys()):
                if u.costume_cds[cid] > 0:
                    u.costume_cds[cid] -= 1
            new_statuses = []
            for st in u.statuses:
                st.remaining_turns -= 1
                if st.remaining_turns > 0:
                    new_statuses.append(st)
            u.statuses = new_statuses
            u.acted_this_turn = False
        for e in state.enemies:
            new_statuses = []
            for st in e.statuses:
                st.remaining_turns -= 1
                if st.remaining_turns > 0:
                    new_statuses.append(st)
            e.statuses = new_statuses

    def _sum_atk_buff(self, unit: UnitState) -> float:
        total = 0.0
        for st in unit.statuses:
            if st.kind == "buff" and st.payload.get("bucket") in ("ATK%", "MATK%", "atk_pct", "matk_pct"):
                raw = st.payload.get("value", 0)
                try:
                    total += float(raw) / 100.0
                except (TypeError, ValueError):
                    # unresolved VALUE ref — ignore rather than fabricate
                    continue
        return total

    def _extract_damage_effect(self, costume: Costume) -> Optional[Dict[str, Any]]:
        for e in costume.effects:
            if not isinstance(e, dict):
                continue
            if e.get("kind") == "damage" or (e.get("damage") and e.get("fn") in ("applyDmg", "applyDamage", None)):
                if e.get("damage"):
                    return e
        for e in costume.effects:
            if isinstance(e, dict) and isinstance(e.get("damage"), dict):
                return e
        return None

    def _skill_pct_and_hits(
        self, costume: Costume, build: UnitBuild
    ) -> Tuple[Optional[float], Optional[int], Dict[str, Any], List[str]]:
        warnings: List[str] = []
        row = costume.level_row(build.enhance)
        values, w = apply_potential_to_values(row.values, costume.skill_potential, build.enabled_potential_slots)
        warnings.extend(w)

        # T8 optional override for Kry Liberated Marauder
        t8 = self.config.t8_kry_liberated_marauder_skill_pct_override
        if t8 is not None and (
            costume.costume_id in ("Kry_3", "Kry_liberated", "Kry_LiberatedMarauder")
            or "解放掠夺者" in (costume.names.cn or "")
        ):
            warnings.append("T8 override applied for Kry Liberated Marauder skill_pct")
            return (
                float(t8),
                2,
                values,
                warnings,
            )

        eff = self._extract_damage_effect(costume)
        if eff is None:
            warnings.append(f"no damage effect on {costume.costume_id}")
            return None, None, values, warnings
        dmg = eff.get("damage") or {}
        href = dmg.get("value_ref") or "VALUE1"
        raw_v = values.get(href)
        if raw_v is None:
            warnings.append(f"missing {href} in level values for {costume.costume_id}+{build.enhance}")
            return None, None, values, warnings
        try:
            skill_pct = float(raw_v) / 100.0
        except (TypeError, ValueError):
            warnings.append(f"non-numeric skill value {href}={raw_v}")
            return None, None, values, warnings

        hc = dmg.get("hit_count")
        if isinstance(hc, int):
            hit_count = hc
        else:
            warnings.append(f"symbolic/non-int hit_count={hc!r}; not fabricating")
            hit_count = None
        return skill_pct, hit_count, values, warnings

    def _damage_type_from_effect(self, eff: Optional[Dict[str, Any]]) -> DamageType:
        if not eff:
            return DamageType.NORMAL
        dmg = eff.get("damage") or {}
        t = (dmg.get("damage_type") or dmg.get("damage_type_cn") or "normal")
        t = str(t).lower()
        mapping = {
            "normal": DamageType.NORMAL,
            "通常": DamageType.NORMAL,
            "fixed": DamageType.FIXED,
            "固定": DamageType.FIXED,
            "pure": DamageType.PURE,
            "纯粹": DamageType.PURE,
            "consumed": DamageType.CONSUMED,
            "消耗": DamageType.CONSUMED,
            "dot": DamageType.DOT,
        }
        return mapping.get(t, DamageType.NORMAL)

    def resolve_action(self, state: BattleState, action: ActionPlan) -> float:
        if action.skip:
            self._emit(state, "skip", f"{action.unit_id} skips")
            return 0.0
        unit = state.find_unit(action.unit_id)
        if unit is None or not unit.alive:
            self._emit(state, "action_abort", f"unit missing/dead: {action.unit_id}")
            return 0.0

        costume_id = action.costume_id or unit.active_costume_id
        pair = self.repo.get_costume(costume_id)
        if pair is None:
            self._emit(state, "action_abort", f"costume missing: {costume_id}")
            return 0.0
        _, costume = pair
        unit.active_costume_id = costume_id

        # SP / CD spend
        sp_cost, sp_source, sp_warns = resolve_sp_for_costume(costume, unit.build.enhance, self.config)
        for w in sp_warns:
            self._emit(state, "warning", w)
        if action.is_basic_attack:
            sp_cost = 0
        if sp_cost is None:
            self._emit(state, "action_abort", "SP unresolved", costume_id=costume_id)
            return 0.0
        if state.sp < sp_cost:
            self._emit(state, "action_abort", "insufficient SP", have=state.sp, need=sp_cost)
            return 0.0
        state.sp -= sp_cost
        self._emit(state, "sp_spend", f"spend {sp_cost} via {sp_source}", sp=state.sp)

        cd = resolve_cd_for_costume(costume, unit.build.enhance) or 0
        if action.is_preemptive and self.config.preemptive_enters_cd:
            unit.costume_cds[costume_id] = max(unit.costume_cds.get(costume_id, 0), cd)
            self._emit(state, "preemptive_cd", f"preemptive enters cd={cd}")
        elif not action.is_basic_attack:
            unit.costume_cds[costume_id] = max(unit.costume_cds.get(costume_id, 0), cd)

        # Apply self buffs before damage if effect_order buff_before_debuff
        self._apply_skill_statuses(state, unit, costume, before_damage=True)

        dealt = 0.0
        if action.is_basic_attack:
            dealt = self._resolve_basic_attack(state, unit, action)
        else:
            dealt = self._resolve_skill_damage(state, unit, costume, action)

        self._apply_skill_statuses(state, unit, costume, before_damage=False)
        unit.acted_this_turn = True
        state.cumulative_damage += dealt
        self._emit(state, "action_done", f"{unit.unit_id} dealt {dealt:.2f}", damage=dealt)
        return dealt

    def _apply_skill_statuses(
        self, state: BattleState, unit: UnitState, costume: Costume, before_damage: bool
    ) -> None:
        cfg = self.config
        buffs = []
        debuffs = []
        for e in costume.effects:
            if not isinstance(e, dict):
                continue
            kind = e.get("kind")
            trigger = e.get("trigger") or ""
            if before_damage and trigger not in ("beforeHit", "onUse", "before_hit", ""):
                # keep simple: modifiers with beforeHit apply before
                if kind != "modifier":
                    continue
            if not before_damage and trigger == "beforeHit" and kind == "modifier":
                continue
            if kind == "modifier":
                mod = e.get("modifier") or {}
                role = mod.get("role") or "deal"
                dur_raw = mod.get("duration")
                try:
                    remaining = int(dur_raw) if dur_raw is not None else 1
                except (TypeError, ValueError):
                    # duration may be VALUE ref; resolve from level values if possible
                    row = costume.level_row(unit.build.enhance)
                    vals, _ = apply_potential_to_values(row.values, costume.skill_potential, unit.build.enabled_potential_slots)
                    if isinstance(dur_raw, str) and dur_raw in vals:
                        try:
                            remaining = int(float(vals[dur_raw]))
                        except (TypeError, ValueError):
                            remaining = 1
                            self._emit(state, "warning", f"unresolved duration ref {dur_raw} on {costume.costume_id}")
                    else:
                        remaining = 1
                        self._emit(state, "warning", f"non-int duration {dur_raw!r} on {costume.costume_id}")
                val_raw = mod.get("value")
                val_resolved = val_raw
                if isinstance(val_raw, str) and val_raw.startswith("VALUE"):
                    row = costume.level_row(unit.build.enhance)
                    vals, _ = apply_potential_to_values(row.values, costume.skill_potential, unit.build.enabled_potential_slots)
                    if val_raw in vals:
                        try:
                            val_resolved = float(vals[val_raw])
                        except (TypeError, ValueError):
                            self._emit(state, "warning", f"unresolved modifier value {val_raw} on {costume.costume_id}")
                    else:
                        self._emit(state, "warning", f"missing modifier value ref {val_raw} on {costume.costume_id}")
                st = StatusEffect(
                    effect_id=f"{costume.costume_id}:{e.get('key')}",
                    kind="buff" if role == "deal" or e.get("apply_target") == "ally" else "debuff",
                    source_costume_id=costume.costume_id,
                    source_unit_id=unit.unit_id,
                    remaining_turns=remaining,
                    payload={
                        "bucket": mod.get("bucket"),
                        "value": val_resolved,
                        "value_raw": val_raw,
                        "zone": (mod.get("damage_zone") or {}).get("zone"),
                        "duration_raw": dur_raw,
                    },
                    stack_group_key=(e.get("applied_state") or {}).get("stackGroupKey"),
                )
                if st.kind == "buff":
                    buffs.append(st)
                else:
                    debuffs.append(st)
        ordered = buffs + debuffs if cfg.effect_order == "buff_before_debuff" else buffs + debuffs
        # apply buffs to self for deal-role
        for st in ordered:
            if st.kind == "buff":
                self._add_status(unit.statuses, st, cfg)
                self._emit(state, "buff_apply", st.effect_id, remaining=st.remaining_turns)

    def _add_status(self, bag: List[StatusEffect], st: StatusEffect, cfg: RuleConfig) -> None:
        if cfg.different_costume_same_buff_stacks:
            bag.append(st)
            return
        # replace same stack group
        bag[:] = [x for x in bag if x.stack_group_key != st.stack_group_key or st.stack_group_key is None]
        bag.append(st)

    def _resolve_basic_attack(self, state: BattleState, unit: UnitState, action: ActionPlan) -> float:
        target = self._pick_target(state, action)
        if target is None:
            return 0.0
        scale = unit.atk
        hit = HitInput(
            scale_stat=scale,
            skill_pct=1.0,
            atk_buff=self._sum_atk_buff(unit),
            chains_before=state.chain,
            def_pct=target.def_pct,
            is_crit=guaranteed_crit_by_weakness_chain(state.weakness_chain, self.config),
            cdmg=unit.crit_damage,
            crit_rate=unit.crit_rate,
            energy_guard=target.energy_guard,
            damage_reductions=tuple(target.damage_reductions),
            weak_point=0.5 if target.is_weak_point else 0.0,
        )
        dmg = calc_hit(hit, self.config)
        self._apply_damage_to_enemy(state, target, dmg, add_chain=True)
        return dmg

    def _resolve_skill_damage(
        self, state: BattleState, unit: UnitState, costume: Costume, action: ActionPlan
    ) -> float:
        skill_pct, hit_count, _values, warnings = self._skill_pct_and_hits(costume, unit.build)
        for w in warnings:
            self._emit(state, "warning", w)
        if skill_pct is None or hit_count is None:
            # 无法解析则 0 伤害，但不崩溃
            return 0.0

        aim = action.target_cell or format_cell(2, 2)
        hit_cells = hits_for_range(
            costume.range,
            aim,
            use_variant=unit.build.use_range_variant,
            board_rows=self.adapter.setup().enemy_rows,
            board_cols=self.adapter.setup().enemy_cols,
        )
        targets = self._enemies_on_cells(state, hit_cells, action.target_part_id)
        if not targets:
            # fallback single aim part
            t = self._pick_target(state, action)
            targets = [t] if t else []

        eff = self._extract_damage_effect(costume)
        dtype = self._damage_type_from_effect(eff)
        scale_attr = (costume.scale_attr or unit.build.character_id and None)
        # scale from costume/character attack type
        ch = self.repo.get_character(unit.character_id)
        atk_type = (costume.attack_type or (ch.attack_type if ch else None) or "物理")
        scale = unit.matk if ("魔" in str(atk_type) or str(atk_type).lower().startswith("m")) else unit.atk

        total = 0.0
        force_crit = guaranteed_crit_by_weakness_chain(state.weakness_chain, self.config)
        for target in targets:
            def_pct = target.mres_pct if ("魔" in str(atk_type) or str(atk_type).lower().startswith("m")) else target.def_pct
            base = HitInput(
                scale_stat=scale,
                skill_pct=skill_pct,
                atk_buff=self._sum_atk_buff(unit),
                chains_before=state.chain,
                def_pct=def_pct,
                is_crit=force_crit,
                cdmg=unit.crit_damage,
                crit_rate=unit.crit_rate,
                energy_guard=target.energy_guard,
                damage_reductions=tuple(target.damage_reductions),
                weak_point=0.5 if target.is_weak_point else 0.0,
                damage_type=dtype,
                element=(costume.element or (ch.element if ch else None)),
            )
            mh = calc_multi_hit(
                base,
                hit_count,
                self.config,
                start_chains=state.chain,
                force_crit_from_weakness=force_crit,
            )
            # apply hit-by-hit for chain progression on shared chain counter
            # calc_multi_hit already progressed internally; sync state.chain from last
            for hr in mh.hits:
                self._apply_damage_to_enemy(state, target, hr.damage, add_chain=True, already_counted=False)
                total += hr.damage
                if target.is_weak_point:
                    state.weakness_chain += 1
            # state.chain already incremented per hit in _apply_damage; but calc_multi_hit used start snapshot.
            # Re-sync: we incremented in apply; good.
            self._emit(
                state,
                "multi_hit",
                f"{costume.costume_id} -> {target.part_id} x{hit_count} = {mh.total_damage:.2f}",
                hits=[h.damage for h in mh.hits],
            )
        return total

    def _apply_damage_to_enemy(
        self,
        state: BattleState,
        target: EnemyPart,
        dmg: float,
        *,
        add_chain: bool = True,
        already_counted: bool = False,
    ) -> None:
        if target.energy_guard > 0:
            # energy guard already partially handled in calc_hit when passed in;
            # here treat remaining absolute HP damage
            pass
        target.hp -= dmg
        if target.hp <= 0:
            target.hp = 0
            target.alive = False
        if add_chain:
            state.chain = min(self.config.chain_cap, state.chain + 1)
        self._emit(state, "hit", f"{target.part_id} -{dmg:.2f} hp={target.hp:.2f}", damage=dmg)

    def _enemies_on_cells(
        self, state: BattleState, cells: Sequence[str], prefer_part: Optional[str]
    ) -> List[EnemyPart]:
        cellset = set(cells)
        out = []
        for e in state.enemies:
            if not e.alive:
                continue
            if format_cell(e.row, e.col) in cellset:
                out.append(e)
        if prefer_part:
            out.sort(key=lambda e: 0 if e.part_id == prefer_part else 1)
        return out

    def _pick_target(self, state: BattleState, action: ActionPlan) -> Optional[EnemyPart]:
        if action.target_part_id:
            e = state.find_enemy(action.target_part_id)
            if e and e.alive:
                return e
        if action.target_cell:
            for e in state.enemies:
                if e.alive and format_cell(e.row, e.col) == action.target_cell:
                    return e
        for e in state.enemies:
            if e.alive:
                return e
        return None

    def run_turn(self, state: BattleState, plan: TurnPlan) -> float:
        state.phase = "player_start"
        self._credit_pending_sp(state)
        state = self.adapter.on_player_turn_start(state, self.config)
        state.chain = 0  # 连锁玩家回合结束重置；回合开始清零
        state.phase = "player_action"
        turn_dmg = 0.0
        for action in plan.actions:
            turn_dmg += self.resolve_action(state, action)
        state.phase = "enemy"
        state = self.adapter.on_enemy_turn(state, self.config)
        state.phase = "turn_end"
        self._tick_cds_and_statuses_end(state)
        state = self.adapter.on_turn_end(state, self.config)
        self._emit(state, "turn_end", f"turn {state.turn} damage={turn_dmg:.2f}", damage=turn_dmg)
        state.turn += 1
        return turn_dmg

    def simulate(self, rotation: RotationPlan) -> SimResult:
        state = self.build_initial_state(rotation.party)
        per_turn: List[float] = []
        messages: List[str] = []
        for turn_plan in rotation.turns:
            if self.adapter.is_battle_over(state):
                messages.append("battle over before planned turns exhausted")
                break
            # align turn index
            state.turn = turn_plan.turn_index
            dmg = self.run_turn(state, turn_plan)
            per_turn.append(dmg)
        return SimResult(final_state=state, per_turn_damage=per_turn, ok=True, messages=messages)
