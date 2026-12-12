# TASK 01.1 – Gazebo V8 Maze Visual Rendering Correction Report

## 1. Visual Corrections Applied

1. **Blender V8 Material Colours** (applied to `<ambient>` at `0.8x` and `<diffuse>` at `1.0x`):
   - **Walls**: `0.12, 0.15, 0.18, 1.0`
   - **Floor**: `0.78, 0.80, 0.82, 1.0` (light grey)
   - **Room markers**: `0.45, 0.72, 0.32, 1.0` (green)
   - **Survivors**: `0.65, 0.025, 0.025, 1.0` (red)
   - **Reference grid**: `0.12, 0.12, 0.12, 1.0` (dark grey)
   - **Launch pad**: `0.04, 0.55, 0.06, 1.0` (green)
2. **Double-Sided Wall Visibility**:
   - Each of the 99 walls uses a `0.002 m` (2 mm) thick `<box>` visual centered on the exact original wall plane, eliminating backface culling and coplanar Z-fighting while keeping collision thickness (`0.02 m`) and wall coordinates unchanged.
3. **Lighting & Scene**:
   - Global `<ambient>` increased to `0.65 0.65 0.65 1.0`, neutral `<background>` `0.90 0.92 0.94 1.0`.
   - Shadows disabled (`<shadows>false</shadows>`, `<cast_shadows>false</cast_shadows>`) with dual directional lights (`sun` + `fill_light`) for clear indoor corridor visibility.
4. **Floor & Grid Z-Fighting Fix**:
   - Room markers offset by `+0.001 m` and reference grid by `+0.002 m` above the `z = 0.0` floor (both remain non-collidable).
5. **Safety Net Strands**:
   - Replaced the solid roof visual with 32 individual `0.006 m` net strands (`1.0 m` spacing in X and Y) at `z = 2.4409 m`, preserving the exact collidable roof (`15.0 x 15.0 x 0.005 m`).
   - Added `--hide-net-visual` flag to `scripts/generate_gazebo_world.py` for an optional net-hidden inspection view.
6. **Default Camera Pose**:
   - Added `<gui><camera name="user_camera"><pose>0.0 -16.0 14.0 0.0 0.68 1.570796</pose></camera></gui>` for an isometric overview of the 15 × 15 m maze.

## 2. Validation & Geometry Preservation

- Backup created: `worlds/nidar_maze.sdf.bak`.
- `python scripts/validate_gazebo_world.py`: **14/14 PASS** (99 walls, 231 grid edges, `0.000000 m` coordinate/height error, collision geometry unchanged).
- `python scripts/test_task02_validation.py`: **4/5 PASS**, with `test_corridor_clearance_strict_1m` reporting `0.9800 m` due to `0.0200 m` collision thickness (unchanged from Task 01/02).

## 3. Unresolved / Runtime Verification

- **Room labels (S1–S6)**: Gazebo Harmonic SDF `<visual>` does not natively render 3D `FONT` text meshes without external mesh assets; room locations remain clearly marked by the 6 green `2.0 x 2.0 m` room marker pads.
- **Live Gazebo launch**: Run in Ubuntu 22.04 WSL2 to inspect the updated visuals:
  ```bash
  cd /mnt/c/Users/Kishor/OneDrive/Desktop/Nidar/NIDAR_Simulation
  gz sdf -k worlds/nidar_maze.sdf
  gz sim worlds/nidar_maze.sdf
  ```
