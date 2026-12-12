# TASK 02 – Gazebo Environment and Collision Validation Report

## 1. Geometry & Deliverable Verification (`scripts/validate_gazebo_environment.py`)

Executed `python scripts/validate_gazebo_environment.py` (10/11 PASS, 1/11 strict-1m FAIL):
- **Task 01 & 01.1 Deliverables**: `generate_gazebo_world.py`, `worlds/nidar_maze.sdf`, `TASK01_GAZEBO_WORLD_REPORT.md`, `TASK01_1_VISUAL_RENDERING_REPORT.md` — `PASS`
- **99 wall segments**: `99/99` — `PASS`
- **231 reference grid edges**: `231/231` — `PASS`
- **Floor collision**: `[15.0, 15.0, 0.1]` m — `PASS`
- **Safety roof collision**: underside at `2.4384 m` — `PASS`
- **Launch pad**: `0.6096 x 0.6096 x 0.01 m` — `PASS`
- **6 survivor models**: `6/6` — `PASS`
- **Corridor clearance >= 1.0 m**: **FAIL** — `effective_min_clearance = 0.9800 m` due to `wall_collision_thickness = 0.0200 m` (nominal zero-thickness corridor is `1.0000 m`).

## 2. Software Compatibility Report (Ubuntu 22.04 WSL2 Audit)

From live terminal output on Ubuntu 22.04 WSL2:
- **Gazebo Harmonic**: `Gazebo Sim, version 8.16.0` (installed & verified with `gz sdf -k worlds/nidar_maze.sdf` -> `Valid.`)
- **ROS 2**: Not sourced/installed
- **ArduPilot SITL**: Not in `PATH`
- **ArduPilot Gazebo plugin**: Not found
- **ros_gz_bridge / MAVROS / GPU acceleration**: Not yet audited inside Ubuntu 22.04 (run `python3 scripts/validate_gazebo_environment.py` and `glxinfo -B` in Ubuntu 22.04).

## 3. Physical Collision & Simulation Performance Tests (Run in Ubuntu 22.04)

Run these commands in Ubuntu 22.04 to measure headless physics RTF/clock and test wall/floor/roof collisions:

```bash
cd /mnt/c/Users/Kishor/OneDrive/Desktop/Nidar/NIDAR_Simulation
python3 scripts/validate_gazebo_environment.py
gz sim -s -r --iterations 500 worlds/nidar_maze.sdf
```

## 4. Remaining Blockers

1. **Corridor clearance**: `0.9800 m < 1.0000 m` with `0.0200 m` wall collision thickness (requires decision: keep `0.02 m` realistic wall thickness or reduce `--wall-collision-thickness`).
2. **Missing flight stack**: ROS 2 Humble, ArduPilot SITL, `ardupilot_gazebo` (`gz-sim8`), and `ros_gz_bridge` / `MAVROS` are not yet installed on Ubuntu 22.04.

## 5. Recommended Approach for Custom AirMouse Drone Integration (Task 03)

1. Install **ArduPilot SITL** + **ardupilot_gazebo** (built for `gz-sim8`) + **ROS 2 Humble** + `ros_gz_bridge` on Ubuntu 22.04.
2. Create a custom AirMouse quadrotor SDF model in `models/airmouse_drone/` sized to fit comfortably inside `0.98 m` corridors (e.g. `<= 0.35 m` tip-to-tip) with `ArduPilotPlugin`, IMU, downward rangefinder/altimeter, and forward/360° LiDAR or depth camera.
3. Spawn the drone at the launch pad `(-7.0, -7.95, 0.05)` and verify hover/flight inside the maze without touching the `2.4384 m` safety net.
