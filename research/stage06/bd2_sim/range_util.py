#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mira 范围格子投影：target_cell + 相对 cells -> 敌方棋盘命中格。"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

from .models import MiraPattern, RangeInfo


def parse_cell(cell: str) -> Tuple[int, int]:
    """Parse 'row-col' (1-index) -> (row, col)."""
    parts = cell.replace(",", "-").split("-")
    if len(parts) != 2:
        raise ValueError(f"invalid cell: {cell}")
    return int(parts[0]), int(parts[1])


def format_cell(row: int, col: int) -> str:
    return f"{row}-{col}"


def grid_size(grid: Optional[str]) -> Tuple[int, int]:
    if not grid:
        return 3, 3
    if "x" in grid:
        a, b = grid.lower().split("x", 1)
        return int(a), int(b)
    return 3, 3


def project_hits(
    pattern: MiraPattern,
    aim_cell: str,
    *,
    board_rows: int = 3,
    board_cols: int = 3,
) -> List[str]:
    """将 Mira 图案投影到敌方棋盘。

    约定：pattern.target_cell 是图案坐标系中的瞄准锚点；
    aim_cell 是敌方棋盘上的实际瞄准格。命中 = aim + (cell - target)。
    越界格子丢弃。
    """
    cells = list(pattern.cells_expanded)
    if not cells and pattern.cells:
        cells = [c.strip() for c in pattern.cells.split(",") if c.strip()]
    if not cells:
        # 无图案时仅命中瞄准格
        r, c = parse_cell(aim_cell)
        if 1 <= r <= board_rows and 1 <= c <= board_cols:
            return [format_cell(r, c)]
        return []

    anchor = pattern.target_cell or cells[0]
    ar, ac = parse_cell(anchor)
    tr, tc = parse_cell(aim_cell)
    hits: List[str] = []
    for cell in cells:
        rr, cc = parse_cell(cell)
        br = tr + (rr - ar)
        bc = tc + (cc - ac)
        if 1 <= br <= board_rows and 1 <= bc <= board_cols:
            hits.append(format_cell(br, bc))
    # stable unique
    seen = set()
    out = []
    for h in hits:
        if h not in seen:
            seen.add(h)
            out.append(h)
    return out


def hits_for_range(
    range_info: RangeInfo,
    aim_cell: str,
    *,
    use_variant: bool = False,
    board_rows: int = 3,
    board_cols: int = 3,
) -> List[str]:
    pattern = range_info.active_pattern(use_variant=use_variant)
    if pattern is None:
        r, c = parse_cell(aim_cell)
        if 1 <= r <= board_rows and 1 <= c <= board_cols:
            return [format_cell(r, c)]
        return []
    return project_hits(pattern, aim_cell, board_rows=board_rows, board_cols=board_cols)
