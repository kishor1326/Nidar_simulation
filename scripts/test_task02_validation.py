#!/usr/bin/env python3
"""Automated Task 02 validation tests for worlds/nidar_maze.sdf."""

from __future__ import annotations

import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


JSON_PATH = Path("geometry/AirMouse_V8_Plane_Final_Geometry.json")
SDF_PATH = Path("worlds/nidar_maze.sdf")


def _vec(text: str | None) -> list[float]:
    return [float(x) for x in text.strip().split()] if text else []


class TestNidarGazeboWorld(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        cls.root = ET.parse(SDF_PATH).getroot()
        cls.world = cls.root.find("world")
        assert cls.world is not None
        cls.models = {m.attrib["name"]: m for m in cls.world.findall("model")}

    def test_wall_count_and_grid_edges(self) -> None:
        maze = self.models["maze_walls"]
        links = maze.findall("link")
        self.assertEqual(len(links), 99)

        edges = set()
        for orient, fixed, start, end in self.data["actual_runs"]:
            for k in range(int(start), int(end)):
                edges.add((orient, int(fixed), k, k + 1))
        self.assertEqual(len(edges), 231)

    def test_floor_roof_and_launch_pad(self) -> None:
        floor_col = _vec(self.models["arena_floor"].findtext("link/collision/geometry/box/size"))
        self.assertEqual(floor_col, [15.0, 15.0, 0.1])

        net_pose = _vec(self.models["safety_net"].findtext("pose"))
        net_size = _vec(self.models["safety_net"].findtext("link/collision/geometry/box/size"))
        roof_underside = net_pose[2] - 0.5 * net_size[2]
        self.assertAlmostEqual(roof_underside, 2.4384, places=3)

        pad_size = _vec(self.models["launch_pad"].findtext("link/collision/geometry/box/size"))
        self.assertAlmostEqual(pad_size[0], 0.6096, places=4)
        self.assertAlmostEqual(pad_size[1], 0.6096, places=4)

    def test_six_survivors_present(self) -> None:
        survivors = [k for k in self.models if k.startswith("v8p_survivor_")]
        self.assertEqual(len(survivors), 6)
        for s in survivors:
            links = self.models[s].findall("link")
            self.assertEqual(len(links), 6)

    def test_physics_and_plugins(self) -> None:
        physics = self.world.find("physics")
        self.assertIsNotNone(physics)
        self.assertEqual(physics.findtext("max_step_size"), "0.001")
        self.assertEqual(physics.findtext("real_time_factor"), "1.0")

        plugins = {p.attrib["filename"] for p in self.world.findall("plugin")}
        for req in [
            "gz-sim-physics-system",
            "gz-sim-user-commands-system",
            "gz-sim-scene-broadcaster-system",
            "gz-sim-sensors-system",
        ]:
            self.assertIn(req, plugins)

    def test_corridor_clearance_strict_1m(self) -> None:
        """Flag if wall collision thickness reduces nominal 1.0 m corridor below 1.0 m."""
        maze = self.models["maze_walls"]
        thicknesses = set()
        for link in maze.findall("link"):
            col_size = _vec(link.findtext("collision/geometry/box/size"))
            thicknesses.add(round(min(col_size[0], col_size[1]), 6))
        self.assertEqual(len(thicknesses), 1)
        thickness = next(iter(thicknesses))
        effective_clearance = 1.0 - thickness
        # Explicitly assert >= 1.0 m so any sub-1m clearance is reported, not silently accepted.
        self.assertGreaterEqual(
            effective_clearance,
            1.0,
            f"Effective corridor clearance is {effective_clearance:.4f} m (< 1.0000 m) "
            f"due to wall_collision_thickness={thickness:.4f} m.",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
