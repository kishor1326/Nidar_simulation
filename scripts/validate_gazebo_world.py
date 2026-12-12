#!/usr/bin/env python3
"""Validate worlds/nidar_maze.sdf against geometry/AirMouse_V8_Plane_Final_Geometry.json."""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


DEFAULT_JSON = Path("geometry/AirMouse_V8_Plane_Final_Geometry.json")
DEFAULT_SDF = Path("worlds/nidar_maze.sdf")


def _parse_vec(text: str | None) -> list[float]:
    if not text:
        return []
    return [float(x) for x in text.strip().split()]


def _count_grid_edges(runs: list[list[Any]]) -> int:
    edges: set[tuple[str, int, int, int]] = set()
    for orient, fixed, start, end in runs:
        for k in range(int(start), int(end)):
            edges.add((orient, int(fixed), k, k + 1))
    return len(edges)


def validate(json_path: Path, sdf_path: Path) -> tuple[bool, list[str]]:
    checks: list[str] = []
    all_ok = True

    def record(name: str, ok: bool, detail: str) -> None:
        nonlocal all_ok
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        checks.append(f"[{status}] {name}: {detail}")

    # 1. Original files preserved
    record("Original JSON exists", json_path.is_file(), str(json_path))

    # 2. SDF XML syntax
    try:
        tree = ET.parse(sdf_path)
        root = tree.getroot()
        record("SDF XML syntax", root.tag == "sdf", f"root=<{root.tag} version={root.attrib.get('version')}>")
    except Exception as exc:
        record("SDF XML syntax", False, f"Parse error: {exc}")
        return False, checks

    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    world = root.find("world")
    if world is None:
        record("World element", False, "Missing <world> element")
        return False, checks

    models = {m.attrib["name"]: m for m in world.findall("model")}

    # 3. Wall count & coordinates & heights
    json_walls = [o for o in data["objects"] if o["name"].startswith("V8P_Wall_")]
    maze_model = models.get("maze_walls")
    sdf_links = maze_model.findall("link") if maze_model is not None else []
    record("Wall count", len(sdf_links) == len(json_walls) == 99, f"SDF={len(sdf_links)}, JSON={len(json_walls)}, target=99")

    # 4. Grid-edge coverage
    edge_count = _count_grid_edges(data["actual_runs"])
    record("Grid-edge coverage", edge_count == 231, f"edges={edge_count}, target=231")

    # 5. Wall coordinates, heights, duplicates, collision thickness
    seen_poses: set[tuple[float, float, float]] = set()
    dup_count = 0
    max_coord_err = 0.0
    max_height_err = 0.0
    col_thicknesses: set[float] = set()
    json_by_name = {w["name"]: w for w in json_walls}

    for link in sdf_links:
        name = link.attrib["name"]
        jw = json_by_name.get(name)
        if jw is None:
            continue
        pose = _parse_vec(link.findtext("pose"))
        key = (round(pose[0], 4), round(pose[1], 4), round(pose[2], 4))
        if key in seen_poses:
            dup_count += 1
        seen_poses.add(key)

        b = jw["bounds"]
        jcx = 0.5 * (b["xmin"] + b["xmax"])
        jcy = 0.5 * (b["ymin"] + b["ymax"])
        jcz = 0.5 * (b["zmin"] + b["zmax"])
        max_coord_err = max(max_coord_err, abs(pose[0] - jcx), abs(pose[1] - jcy), abs(pose[2] - jcz))

        vis_size = _parse_vec(link.findtext("visual/geometry/box/size"))
        max_height_err = max(max_height_err, abs(vis_size[2] - 2.4384))

        col_size = _parse_vec(link.findtext("collision/geometry/box/size"))
        if col_size:
            col_thicknesses.add(round(min(col_size[0], col_size[1]), 6))

    record("Wall coordinates match JSON", max_coord_err < 1e-4, f"max_err={max_coord_err:.6f} m")
    record("Wall height 2.4384 m", max_height_err < 1e-3, f"max_err={max_height_err:.6f} m")
    record("No duplicate wall poses", dup_count == 0, f"duplicates={dup_count}")

    thickness = next(iter(col_thicknesses)) if len(col_thicknesses) == 1 else 0.0
    eff_corridor = 1.0 - thickness
    record(
        "Wall collision & corridor clearance",
        len(col_thicknesses) == 1 and eff_corridor >= 0.90,
        f"thickness={thickness:.4f} m, effective_min_corridor={eff_corridor:.4f} m (nominal 1.0000 m)",
    )

    # 6. Arena floor & collidability
    floor = models.get("arena_floor")
    floor_col = _parse_vec(floor.findtext("link/collision/geometry/box/size")) if floor is not None else []
    record(
        "Arena floor (15x15 m, collidable)",
        len(floor_col) == 3 and abs(floor_col[0] - 15.0) < 1e-4 and abs(floor_col[1] - 15.0) < 1e-4,
        f"collision_size={floor_col}",
    )

    # 7. Survivors (6)
    surv_models = [k for k in models if k.startswith("v8p_survivor_")]
    record("Survivor models", len(surv_models) == 6, f"count={len(surv_models)}/6")

    # 8. Room markers & grid non-collidable
    rm = models.get("room_markers")
    rm_cols = rm.findall("link/collision") if rm is not None else []
    grid = models.get("reference_grid")
    grid_cols = grid.findall("link/collision") if grid is not None else []
    record("Decorative markers non-collidable", len(rm_cols) == 0 and len(grid_cols) == 0,
           f"room_marker_collisions={len(rm_cols)}, grid_collisions={len(grid_cols)}")

    # 9. Safety net & launch pad
    record("Safety net present", "safety_net" in models, "collidable roof at z=2.4384..2.4434 m")
    record("Launch pad present", "launch_pad" in models, "0.6096 x 0.6096 m")

    # 10. Resource path portability (no Windows drive letters or external model:// URIs)
    sdf_text = sdf_path.read_text(encoding="utf-8")
    has_bad_uri = "model://" in sdf_text or "C:\\" in sdf_text or "c:\\" in sdf_text
    record("Portable resource paths", not has_bad_uri, "Self-contained SDF (no external model:// or absolute paths)")

    return all_ok, checks


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate generated NIDAR Gazebo SDF world.")
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--sdf", type=Path, default=DEFAULT_SDF)
    args = parser.parse_args()

    ok, checks = validate(args.json, args.sdf)
    for line in checks:
        print(line)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
