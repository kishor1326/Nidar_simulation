# TASK 01 – NIDAR AirMouse Blender Maze to Gazebo World Conversion Report

## 1. Existing Geometry Audit

- **Source JSON**: `geometry/AirMouse_V8_Plane_Final_Geometry.json` (770,975 bytes, unmodified)
  - `scene`: `AirMouse_V8_PDF_Reference_Plane`
  - `unit_system`: `METRIC`, `scale_length`: `1.0`, `wall_thickness_m`: `0.0`
  - `objects`: 186 total (177 `MESH`, 8 `FONT`, 1 `CURVE`)
    - 99 walls (`V8P_Wall_001`..`V8P_Wall_099`), height `2.4384 m`
    - 1 arena floor (`V8P_Arena_Floor`), `15.0 x 15.0 x 0.1 m` centered at `(0, 0, -0.05)`
    - 6 room markers (`V8P_Room_01_Marker`..`V8P_Room_06_Marker`), `2.0 x 2.0 m`
    - 32 reference grid lines (`V8P_Grid_X_00`..`15`, `V8P_Grid_Y_00`..`15`), `1.0 m` spacing
    - 6 survivors (`V8P_Survivor_01`..`06`), 6 links each (Torso, Head, LegL, LegR, ArmL, ArmR)
    - 1 safety net (`V8P_Safety_Net`), `15.0 x 15.0 x 0.005 m` at `z = 2.4384..2.4434 m`
    - Launch base (`1.1 x 0.9 x 0.1 m`), launch pad (`0.6096 x 0.6096 x 0.01 m` at `[-7.0, -7.95, 0.005]`), GCS base (`2.2 x 0.6 x 0.05 m`)
    - 8 `FONT` labels (S1–S6, H, GCS)
- **STL**: `geometry/NIDAR_AirMouse_Maze.stl` (1,947,284 bytes, 38,944 triangles, unmodified)
  - Bounding box: `[-7.7, -9.35, -0.1]` to `[7.5, 7.5, 2.4434]` m, matching the JSON scene.
- **Blender**: `blender/AirMouse_V8_Final_Plane_Maze.blend` (2,585,483 bytes, unmodified).

## 2. Original vs. Generated Geometry Comparison

| Metric | Target / JSON | Generated SDF (`worlds/nidar_maze.sdf`) | Status |
| :--- | :--- | :--- | :--- |
| Arena Size | 15 x 15 m | 15.0 x 15.0 m | PASS |
| Wall Count | 99 | 99 | PASS |
| Unit Grid Edges | 231 | 231 | PASS |
| Wall Height | 2.4384 m | 2.4384 m (max err 0.000000 m) | PASS |
| Wall Coordinates | Exact JSON bounds | Max err 0.000000 m | PASS |
| Launch Pad | 0.6096 x 0.6096 m | 0.6096 x 0.6096 m | PASS |
| Survivors | 6 | 6 (36 links total) | PASS |
| Safety Net | z = 2.4384..2.4434 m | Collidable roof at z = 2.4384..2.4434 m | PASS |

## 3. Collision Clearance Report

- Original Blender walls are zero-thickness planes (`wall_thickness_m = 0.0`).
- **Visual geometry**: `0.001 m` (1 mm) thick boxes centered on the exact original wall planes (Ogre2-safe).
- **Collision geometry**: Configurable via `--wall-collision-thickness` (default `0.02 m` = 2 cm).
- **Effective minimum corridor clearance**: `1.0000 - 0.0200 = 0.9800 m` (2 cm reduction from nominal 1.0 m; original wall centerlines are untouched).
- **Non-collidable elements**: `room_markers` and `reference_grid` have visual geometry only (`0` collision elements).
- **Collidable elements**: `arena_floor`, `maze_walls`, `safety_net`, `launch_base`, `launch_pad`, `gcs_base`, and `v8p_survivor_01`..`06`.

## 4. Validation Results

Executed `python scripts/validate_gazebo_world.py`: **14/14 checks PASS** (SDF 1.9 XML syntax, 99 walls, 231 grid edges, 0.000000 m coordinate/height error, 0 duplicates, portable self-contained SDF).

## 5. Software Environment Audit

- **OS**: Windows (PowerShell 5.1).
- **Python**: `Python 3.11.9` installed and used for generation and validation.
- **WSL2**: `wsl --list --quiet` returned `Wsl/E_ACCESSDENIED` in this environment.
- **Gazebo Harmonic / ROS 2 / ArduPilot SITL / ArduPilot Gazebo Plugin**: Not installed or accessible on Windows in this session; live `gz sim` execution was not run.

## 6. Exact Launch Commands (Ubuntu 22.04/24.04 or WSL2 with Gazebo Harmonic)

```bash
# Validate SDF schema (if gz-tools is installed)
gz sdf -k worlds/nidar_maze.sdf

# Launch the maze in Gazebo Harmonic
gz sim worlds/nidar_maze.sdf
```

## 7. Blockers & Recommendations

- **Blocker**: Gazebo Harmonic is not available in the current Windows shell (`Wsl/E_ACCESSDENIED` for WSL2).
- **Recommendation**: Run `gz sdf -k worlds/nidar_maze.sdf` and `gz sim worlds/nidar_maze.sdf` inside Ubuntu/WSL2 to verify runtime rendering and physics before Task 02 (drone & ArduPilot SITL integration).
