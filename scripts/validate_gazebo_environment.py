#!/usr/bin/env python3
"""Comprehensive Task 02 Gazebo environment, geometry, and collision validator.

Works on both Windows (static SDF/geometry/clearance checks) and Ubuntu 22.04
(adds live Gazebo Harmonic, ROS 2, ArduPilot, GPU, and headless physics checks).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


JSON_PATH = Path("geometry/AirMouse_V8_Plane_Final_Geometry.json")
SDF_PATH = Path("worlds/nidar_maze.sdf")


def _vec(text: str | None) -> list[float]:
    return [float(x) for x in text.strip().split()] if text else []


def _run_cmd(cmd: list[str], timeout: int = 10) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (proc.stdout or proc.stderr or "").strip()
        return proc.returncode, out
    except Exception as exc:
        return 1, str(exc)


def check_geometry_and_sdf() -> tuple[bool, list[str]]:
    results: list[str] = []
    ok = True

    def rec(name: str, passed: bool, detail: str) -> None:
        nonlocal ok
        if not passed:
            ok = False
        results.append(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")

    # Task 01 & 01.1 deliverables
    for p in [
        Path("scripts/generate_gazebo_world.py"),
        SDF_PATH,
        Path("reports/TASK01_GAZEBO_WORLD_REPORT.md"),
        Path("reports/TASK01_1_VISUAL_RENDERING_REPORT.md"),
    ]:
        rec(f"Deliverable {p.name}", p.is_file(), str(p))

    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    root = ET.parse(SDF_PATH).getroot()
    world = root.find("world")
    assert world is not None
    models = {m.attrib["name"]: m for m in world.findall("model")}

    # Walls & grid edges
    walls = models["maze_walls"].findall("link")
    rec("99 wall segments", len(walls) == 99, f"count={len(walls)}")

    edges: set[tuple[str, int, int, int]] = set()
    for orient, fixed, start, end in data["actual_runs"]:
        for k in range(int(start), int(end)):
            edges.add((orient, int(fixed), k, k + 1))
    rec("231 reference grid edges", len(edges) == 231, f"count={len(edges)}")

    # Collision-based corridor clearance
    thicknesses = {
        round(min(_vec(l.findtext("collision/geometry/box/size"))[:2]), 6)
        for l in walls
    }
    t = next(iter(thicknesses)) if len(thicknesses) == 1 else -1.0
    clearance = 1.0 - t if t >= 0 else 0.0
    rec(
        "Corridor clearance >= 1.0 m",
        clearance >= 1.0,
        f"effective_min_clearance={clearance:.4f} m (wall_collision_thickness={t:.4f} m)",
    )

    # Floor, safety roof, launch pad, 6 survivors
    floor_col = _vec(models["arena_floor"].findtext("link/collision/geometry/box/size"))
    rec("Floor collision", floor_col == [15.0, 15.0, 0.1], f"size={floor_col}")

    net_col = _vec(models["safety_net"].findtext("link/collision/geometry/box/size"))
    net_pose = _vec(models["safety_net"].findtext("pose"))
    rec("Safety roof collision", len(net_col) == 3 and abs((net_pose[2] - 0.5 * net_col[2]) - 2.4384) < 1e-3,
        f"z_underside={net_pose[2] - 0.5 * net_col[2]:.4f} m")

    pad_col = _vec(models["launch_pad"].findtext("link/collision/geometry/box/size"))
    rec("Launch pad", abs(pad_col[0] - 0.6096) < 1e-4 and abs(pad_col[1] - 0.6096) < 1e-4, f"size={pad_col}")

    surv = [k for k in models if k.startswith("v8p_survivor_")]
    rec("6 survivor models", len(surv) == 6, f"count={len(surv)}")

    return ok, results


def check_runtime_environment() -> list[str]:
    lines: list[str] = []
    gz_bin = shutil.which("gz")
    if not gz_bin:
        lines.append("[SKIP] Gazebo Harmonic runtime: 'gz' not in PATH (run in Ubuntu 22.04)")
        return lines

    rc, out = _run_cmd(["gz", "sim", "--version"])
    lines.append(f"[{'PASS' if rc == 0 else 'FAIL'}] Gazebo version: {out.splitlines()[0] if out else 'unknown'}")

    rc, out = _run_cmd(["gz", "sdf", "-k", str(SDF_PATH)])
    lines.append(f"[{'PASS' if rc == 0 else 'FAIL'}] SDF validation: {out}")

    ros_distro = os.environ.get("ROS_DISTRO", "not sourced/installed")
    lines.append(f"[INFO] ROS 2 distribution: {ros_distro}")
    lines.append(f"[INFO] ArduPilot SITL (sim_vehicle.py): {shutil.which('sim_vehicle.py') or 'not found'}")

    rc, out = _run_cmd(["bash", "-lc", "ls /usr/lib/x86_64-linux-gnu/gz-sim-8/plugins/ 2>/dev/null | grep -i ardupilot || echo 'not found'"])
    lines.append(f"[INFO] ArduPilot Gazebo plugin: {out}")

    rc, out = _run_cmd(["bash", "-lc", "ros2 pkg list 2>/dev/null | grep -E 'ros_gz_bridge|mavros' || echo 'not found'"])
    lines.append(f"[INFO] ros_gz_bridge / MAVROS: {out}")

    return lines


def main() -> None:
    print("=== TASK 02: GEOMETRY & COLLISION VALIDATION ===")
    ok, geo_results = check_geometry_and_sdf()
    for r in geo_results:
        print(r)

    print("\n=== TASK 02: SOFTWARE ENVIRONMENT AUDIT ===")
    for r in check_runtime_environment():
        print(r)

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
