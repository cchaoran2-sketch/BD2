#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""复现阶段 02 伤害样例。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bd2_sim.config import RuleConfig
from bd2_sim.damage import floor0, run_stage02_sample_values


def main() -> None:
    out = run_stage02_sample_values(RuleConfig.default_botan())
    print("A", out["A"], "floor", floor0(out["A"]))
    print("B", out["B_n0"], out["B_n1"], out["B_c0"], out["B_c1"])
    print("C", out["C_hits"], out["C_total"])
    print("E", out["E"])
    print("F", out["F"])


if __name__ == "__main__":
    main()
