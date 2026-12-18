#!/usr/bin/env python3
"""Stage04 structural validation without external jsonschema dependency."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = [
    "schema.json",
    "schema.md",
    "fiend-hunter-model.json",
    "fiend-hunter-model.md",
    "guild-raid-model.json",
    "guild-raid-model.md",
    "sources.md",
    "gaps.md",
    "stage04-report.md",
]
ERRS: list[str] = []
OKS: list[str] = []


def need(cond: bool, msg: str) -> None:
    if cond:
        OKS.append(msg)
    else:
        ERRS.append(msg)


def main() -> int:
    for name in REQUIRED:
        p = ROOT / name
        need(p.exists() and p.stat().st_size > 0, f"deliverable exists: {name}")

    schema = json.loads((ROOT / "schema.json").read_text(encoding="utf-8"))
    fh = json.loads((ROOT / "fiend-hunter-model.json").read_text(encoding="utf-8"))
    gr = json.loads((ROOT / "guild-raid-model.json").read_text(encoding="utf-8"))
    OKS.append("JSON parse: schema/fh/gr")

    for label, doc, mode in [("FH", fh, "fiend_hunter"), ("GR", gr, "guild_raid")]:
        need(doc.get("meta", {}).get("mode_id") == mode, f"{label} meta.mode_id == {mode}")
        for key in [
            "board_and_team",
            "boss_structure",
            "boss_skills_and_mechanics",
            "scoring_and_rewards",
            "configurable_flags",
            "simulator_state_hooks",
        ]:
            need(key in doc, f"{label} has {key}")
        flags = doc.get("configurable_flags", {})
        for t in ["T1", "T2", "T3", "T4", "T7", "T8"]:
            need(any(t in k for k in flags), f"{label} flags cover stage02 {t}")
        need("stage01_T5_weak_point_guaranteed_crit_threshold" in flags, f"{label} has locked T5 flag")
        need(flags.get("stage01_T5_weak_point_guaranteed_crit_threshold", {}).get("default") == "gt_3", f"{label} T5 default gt_3")
        need(flags.get("stage01_T5_weak_point_guaranteed_crit_threshold", {}).get("locked") is True, f"{label} T5 locked")

    # Isolation checks
    need("lancelot" not in fh, "FH must not have top-level lancelot")
    need("lancelot" in gr, "GR must have lancelot")
    need(fh.get("board_and_team", {}).get("teams", {}).get("max_teams") == 3, "FH max_teams=3")
    need(gr.get("board_and_team", {}).get("teams", {}).get("max_teams") == 1, "GR max_teams=1")
    need(fh["board_and_team"]["player_grid"]["rows"] == 3 and fh["board_and_team"]["player_grid"]["cols"] == 4, "FH 3x4")
    need(gr["board_and_team"]["player_grid"]["rows"] == 5 and gr["board_and_team"]["player_grid"]["cols"] == 5, "GR 5x5")
    need("poise" in fh.get("boss_skills_and_mechanics", {}), "FH has poise")
    need("poise" not in gr.get("boss_skills_and_mechanics", {}), "GR must not use FH poise block")
    need("selection_display" in gr.get("boss_skills_and_mechanics", {}).get("skill_types", {}), "GR skill selection_display present")

    # Weak point comparator
    need(fh["boss_structure"]["weak_points"]["threshold_comparator"] == ">", "FH weak >3")
    need(gr["boss_structure"]["weak_points"]["threshold_comparator"] == ">", "GR weak >3")

    # AnnotatedRule-like leaves: sample critical rules have verification_status
    def walk_status(obj, path=""):
        if isinstance(obj, dict):
            if "verification_status" in obj and "statement" in obj:
                st = obj["verification_status"]
                if st not in ("已验证", "社区推导", "待验证", "用户确认"):
                    ERRS.append(f"bad status at {path}: {st}")
            for k, v in obj.items():
                walk_status(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk_status(v, f"{path}[{i}]")

    walk_status(fh, "fh")
    walk_status(gr, "gr")

    # schema snapshot modes
    snap = schema.get("mode_contract_snapshot", {})
    need(set(snap.keys()) == {"fiend_hunter", "guild_raid"}, "schema snapshot has both modes")
    need("no_cross_mode_import" in schema.get("validation_rules", {}), "schema isolation rule present")

    print("=== OK ===")
    for m in OKS:
        print("  +", m)
    if ERRS:
        print("=== FAIL ===")
        for m in ERRS:
            print("  -", m)
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
