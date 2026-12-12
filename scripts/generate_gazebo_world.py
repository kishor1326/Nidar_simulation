#!/usr/bin/env python3
"""Generate a Gazebo Harmonic SDFormat world from the NIDAR AirMouse maze JSON.

Reads geometry/AirMouse_V8_Plane_Final_Geometry.json without modifying any
original files and writes a self-contained, portable SDF 1.9 world to
worlds/nidar_maze.sdf with Blender-matched visual materials, double-sided
wall boxes, Z-fighting-free grid/markers, individual safety-net strands, and
balanced indoor lighting.
"""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


DEFAULT_INPUT = Path("geometry/AirMouse_V8_Plane_Final_Geometry.json")
DEFAULT_OUTPUT = Path("worlds/nidar_maze.sdf")
DEFAULT_WALL_COLLISION_THICKNESS = 0.02  # metres (2 cm)
VISUAL_PLANE_THICKNESS = 0.002  # metres (2 mm) double-sided Ogre2-safe box

# Blender V8 reference RGBA values
MAT_WALLS = (0.12, 0.15, 0.18, 1.0)
MAT_FLOOR = (0.78, 0.80, 0.82, 1.0)
MAT_ROOM_MARKERS = (0.45, 0.72, 0.32, 1.0)
MAT_SURVIVORS = (0.65, 0.025, 0.025, 1.0)
MAT_GRID = (0.12, 0.12, 0.12, 1.0)
MAT_LAUNCH_PAD = (0.04, 0.55, 0.06, 1.0)
MAT_SAFETY_NET = (0.25, 0.28, 0.32, 0.85)


def _fmt_vec(vals: list[float] | tuple[float, ...]) -> str:
    return " ".join(f"{v:.6f}" for v in vals)


def _sub(parent: ET.Element, tag: str, text: str | None = None, **attrib: str) -> ET.Element:
    elem = ET.SubElement(parent, tag, attrib)
    if text is not None:
        elem.text = text
    return elem


def _add_material(
    visual: ET.Element,
    rgba: tuple[float, float, float, float],
    ambient_scale: float = 0.8,
    specular: tuple[float, float, float, float] = (0.08, 0.08, 0.08, 1.0),
) -> None:
    mat = _sub(visual, "material")
    ambient = (rgba[0] * ambient_scale, rgba[1] * ambient_scale, rgba[2] * ambient_scale, rgba[3])
    _sub(mat, "ambient", _fmt_vec(ambient))
    _sub(mat, "diffuse", _fmt_vec(rgba))
    _sub(mat, "specular", _fmt_vec(specular))


def _add_box_geometry(parent: ET.Element, size: tuple[float, float, float]) -> None:
    geom = _sub(parent, "geometry")
    box = _sub(geom, "box")
    _sub(box, "size", _fmt_vec(size))


def _bounds_center(bounds: dict[str, float]) -> tuple[float, float, float]:
    return (
        0.5 * (bounds["xmin"] + bounds["xmax"]),
        0.5 * (bounds["ymin"] + bounds["ymax"]),
        0.5 * (bounds["zmin"] + bounds["zmax"]),
    )


def _bounds_size(bounds: dict[str, float]) -> tuple[float, float, float]:
    return (
        bounds["xmax"] - bounds["xmin"],
        bounds["ymax"] - bounds["ymin"],
        bounds["zmax"] - bounds["zmin"],
    )


def _add_static_box_model(
    world: ET.Element,
    name: str,
    pose: tuple[float, float, float, float, float, float],
    visual_size: tuple[float, float, float],
    collision_size: tuple[float, float, float] | None,
    rgba: tuple[float, float, float, float],
) -> None:
    model = _sub(world, "model", name=name)
    _sub(model, "static", "true")
    _sub(model, "pose", _fmt_vec(pose))
    link = _sub(model, "link", name="link")

    if collision_size is not None:
        col = _sub(link, "collision", name="collision")
        _add_box_geometry(col, collision_size)

    vis = _sub(link, "visual", name="visual")
    _add_box_geometry(vis, visual_size)
    _add_material(vis, rgba)


def _add_walls_model(
    world: ET.Element,
    walls: list[dict[str, Any]],
    collision_thickness: float,
) -> None:
    model = _sub(world, "model", name="maze_walls")
    _sub(model, "static", "true")
    _sub(model, "pose", "0 0 0 0 0 0")

    for w in walls:
        bounds = w["bounds"]
        cx, cy, cz = _bounds_center(bounds)
        dx, dy, dz = _bounds_size(bounds)

        if dx >= dy:
            vis_size = (max(dx, VISUAL_PLANE_THICKNESS), VISUAL_PLANE_THICKNESS, dz)
            col_size = (max(dx, collision_thickness), collision_thickness, dz)
        else:
            vis_size = (VISUAL_PLANE_THICKNESS, max(dy, VISUAL_PLANE_THICKNESS), dz)
            col_size = (collision_thickness, max(dy, collision_thickness), dz)

        link = _sub(model, "link", name=w["name"])
        _sub(link, "pose", _fmt_vec((cx, cy, cz, 0.0, 0.0, 0.0)))

        if collision_thickness > 0.0:
            col = _sub(link, "collision", name="collision")
            _add_box_geometry(col, col_size)

        vis = _sub(link, "visual", name="visual")
        _add_box_geometry(vis, vis_size)
        _add_material(vis, MAT_WALLS)


def _add_survivors(world: ET.Element, survivor_objs: list[dict[str, Any]]) -> None:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for obj in survivor_objs:
        parts = obj["name"].split("_")
        sid = "_".join(parts[:3])
        grouped.setdefault(sid, []).append(obj)

    for sid, parts in sorted(grouped.items()):
        model = _sub(world, "model", name=sid.lower())
        _sub(model, "static", "true")
        _sub(model, "pose", "0 0 0 0 0 0")

        for part in parts:
            cx, cy, cz = _bounds_center(part["bounds"])
            sx, sy, sz = _bounds_size(part["bounds"])
            link = _sub(model, "link", name=part["name"])
            _sub(link, "pose", _fmt_vec((cx, cy, cz, 0.0, 0.0, 0.0)))

            col = _sub(link, "collision", name="collision")
            _add_box_geometry(col, (sx, sy, sz))

            vis = _sub(link, "visual", name="visual")
            _add_box_geometry(vis, (sx, sy, sz))
            _add_material(vis, MAT_SURVIVORS)


def _add_visual_only_group(
    world: ET.Element,
    model_name: str,
    objects: list[dict[str, Any]],
    rgba: tuple[float, float, float, float],
    z_offset: float = 0.0,
) -> None:
    model = _sub(world, "model", name=model_name)
    _sub(model, "static", "true")
    _sub(model, "pose", "0 0 0 0 0 0")

    for obj in objects:
        cx, cy, cz = _bounds_center(obj["bounds"])
        sx, sy, sz = _bounds_size(obj["bounds"])
        vis_size = (
            max(sx, VISUAL_PLANE_THICKNESS),
            max(sy, VISUAL_PLANE_THICKNESS),
            max(sz, VISUAL_PLANE_THICKNESS),
        )
        link = _sub(model, "link", name=obj["name"])
        _sub(link, "pose", _fmt_vec((cx, cy, cz + z_offset, 0.0, 0.0, 0.0)))
        vis = _sub(link, "visual", name="visual")
        _add_box_geometry(vis, vis_size)
        _add_material(vis, rgba)


def _add_safety_net(
    world: ET.Element,
    net_obj: dict[str, Any],
    hide_visual: bool = False,
) -> None:
    nc = _bounds_center(net_obj["bounds"])
    ns = _bounds_size(net_obj["bounds"])
    model = _sub(world, "model", name="safety_net")
    _sub(model, "static", "true")
    _sub(model, "pose", _fmt_vec((nc[0], nc[1], nc[2], 0.0, 0.0, 0.0)))
    link = _sub(model, "link", name="link")

    # Preserve exact collidable roof
    col = _sub(link, "collision", name="collision")
    _add_box_geometry(col, ns)

    if hide_visual:
        return

    # Render individual 1 m spaced net strands instead of an opaque roof
    strand_w = 0.006
    strand_h = 0.005
    for i in range(-7, 8):
        vx = _sub(link, "visual", name=f"net_x_{i + 7:02d}")
        _sub(vx, "pose", _fmt_vec((float(i), 0.0, 0.0, 0.0, 0.0, 0.0)))
        _add_box_geometry(vx, (strand_w, ns[1], strand_h))
        _add_material(vx, MAT_SAFETY_NET)

        vy = _sub(link, "visual", name=f"net_y_{i + 7:02d}")
        _sub(vy, "pose", _fmt_vec((0.0, float(i), 0.0, 0.0, 0.0, 0.0)))
        _add_box_geometry(vy, (ns[0], strand_w, strand_h))
        _add_material(vy, MAT_SAFETY_NET)


def build_sdf(
    data: dict[str, Any],
    collision_thickness: float,
    hide_net_visual: bool = False,
) -> ET.ElementTree:
    sdf = ET.Element("sdf", version="1.9")
    world = _sub(sdf, "world", name="nidar_airmouse_maze")

    physics = _sub(world, "physics", name="1ms", type="ignored")
    _sub(physics, "max_step_size", "0.001")
    _sub(physics, "real_time_factor", "1.0")

    _sub(world, "gravity", "0 0 -9.80665")
    _sub(world, "magnetic_field", "5.5645e-06 2.28758e-05 -4.23884e-05")
    _sub(world, "atmosphere", type="adiabatic")

    plugins = [
        ("gz-sim-physics-system", "gz::sim::systems::Physics", None),
        ("gz-sim-user-commands-system", "gz::sim::systems::UserCommands", None),
        ("gz-sim-scene-broadcaster-system", "gz::sim::systems::SceneBroadcaster", None),
        ("gz-sim-sensors-system", "gz::sim::systems::Sensors", ("render_engine", "ogre2")),
        ("gz-sim-imu-system", "gz::sim::systems::Imu", None),
        ("gz-sim-contact-system", "gz::sim::systems::Contact", None),
    ]
    for filename, name, extra in plugins:
        p = _sub(world, "plugin", filename=filename, name=name)
        if extra is not None:
            _sub(p, extra[0], extra[1])

    scene = _sub(world, "scene")
    _sub(scene, "ambient", "0.65 0.65 0.65 1.0")
    _sub(scene, "background", "0.90 0.92 0.94 1.0")
    _sub(scene, "shadows", "false")
    _sub(scene, "grid", "false")

    gui = _sub(world, "gui", fullscreen="0")
    cam = _sub(gui, "camera", name="user_camera")
    _sub(cam, "pose", "0.0 -16.0 14.0 0.0 0.68 1.570796")

    sun = _sub(world, "light", type="directional", name="sun")
    _sub(sun, "cast_shadows", "false")
    _sub(sun, "pose", "0 0 18 0 0 0")
    _sub(sun, "diffuse", "0.85 0.85 0.85 1")
    _sub(sun, "specular", "0.15 0.15 0.15 1")
    _sub(sun, "direction", "-0.3 0.25 -0.92")

    fill = _sub(world, "light", type="directional", name="fill_light")
    _sub(fill, "cast_shadows", "false")
    _sub(fill, "pose", "0 0 18 0 0 0")
    _sub(fill, "diffuse", "0.45 0.45 0.45 1")
    _sub(fill, "specular", "0.05 0.05 0.05 1")
    _sub(fill, "direction", "0.3 -0.25 -0.92")

    objects = data["objects"]
    by_name = {o["name"]: o for o in objects}

    floor = by_name["V8P_Arena_Floor"]
    fc = _bounds_center(floor["bounds"])
    fs = _bounds_size(floor["bounds"])
    _add_static_box_model(
        world,
        name="arena_floor",
        pose=(fc[0], fc[1], fc[2], 0.0, 0.0, 0.0),
        visual_size=fs,
        collision_size=fs,
        rgba=MAT_FLOOR,
    )

    walls = [o for o in objects if o["name"].startswith("V8P_Wall_")]
    _add_walls_model(world, walls, collision_thickness=collision_thickness)

    _add_safety_net(world, by_name["V8P_Safety_Net"], hide_visual=hide_net_visual)

    for key, mname, rgba in [
        ("V8P_Launch_Base", "launch_base", (0.25, 0.27, 0.30, 1.0)),
        ("V8P_Launch_Pad", "launch_pad", MAT_LAUNCH_PAD),
        ("V8P_GCS_Base", "gcs_base", (0.25, 0.27, 0.30, 1.0)),
    ]:
        if key in by_name:
            obj = by_name[key]
            oc = _bounds_center(obj["bounds"])
            os = _bounds_size(obj["bounds"])
            _add_static_box_model(
                world,
                name=mname,
                pose=(oc[0], oc[1], oc[2], 0.0, 0.0, 0.0),
                visual_size=os,
                collision_size=os,
                rgba=rgba,
            )

    room_markers = [o for o in objects if o["name"].startswith("V8P_Room_") and o["name"].endswith("_Marker")]
    _add_visual_only_group(
        world,
        model_name="room_markers",
        objects=room_markers,
        rgba=MAT_ROOM_MARKERS,
        z_offset=0.001,
    )

    grid_objs = [o for o in objects if o["name"].startswith("V8P_Grid_")]
    _add_visual_only_group(
        world,
        model_name="reference_grid",
        objects=grid_objs,
        rgba=MAT_GRID,
        z_offset=0.002,
    )

    survivor_objs = [o for o in objects if o["name"].startswith("V8P_Survivor_")]
    _add_survivors(world, survivor_objs)

    tree = ET.ElementTree(sdf)
    ET.indent(tree, space="  ")
    return tree


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Gazebo Harmonic SDF world from NIDAR maze JSON.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Input geometry JSON path.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output SDF world path.")
    parser.add_argument(
        "--wall-collision-thickness",
        type=float,
        default=DEFAULT_WALL_COLLISION_THICKNESS,
        help="Wall collision box thickness in metres (default: 0.02).",
    )
    parser.add_argument(
        "--hide-net-visual",
        action="store_true",
        help="Hide safety net visual strands while preserving its collision geometry.",
    )
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8") as f:
        data = json.load(f)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    tree = build_sdf(
        data,
        collision_thickness=args.wall_collision_thickness,
        hide_net_visual=args.hide_net_visual,
    )
    tree.write(args.output, encoding="utf-8", xml_declaration=True)
    print(f"Generated {args.output} (wall_collision_thickness={args.wall_collision_thickness} m)")


if __name__ == "__main__":
    main()
