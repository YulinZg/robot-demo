# ROS2 Mac Demo Environment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Dockerized ROS2 demo environment on macOS with a Web teleoperation console, ROS2 gateway, simulated base, safety behavior, and local logs.

**Architecture:** The Mac hosts the source tree and browser UI. Docker runs Ubuntu 24.04 with ROS2 Jazzy, builds the ROS2 workspace, and launches `simulated_base` plus `robot_gateway`. The Web console connects to the gateway over WebSocket, publishes velocity commands, and displays odometry, battery, and diagnostic state.

**Tech Stack:** Docker Compose, Ubuntu 24.04, ROS2 Jazzy, Python `rclpy`, FastAPI/Uvicorn, static HTML/CSS/JavaScript, pytest.

---

## File Structure

- Create `.gitignore`: ignore ROS build artifacts, logs, Python caches, macOS metadata, and virtual environments.
- Create `Makefile`: small command wrapper for Docker build, run, shell, and tests.
- Create `README.md`: explain project purpose, Mac/Docker workflow, commands, safety caveats, and next steps.
- Create `docker/Dockerfile`: ROS2 Jazzy development image with colcon, pytest, FastAPI, Uvicorn, and debugging tools.
- Create `docker/docker-compose.yml`: mount the repo into `/workspace`, expose port `8000`, and run the bringup launch file.
- Create `docker/entrypoint.sh`: source ROS2 and workspace setup before running commands.
- Create `ros2_ws/src/simulated_base`: Python ROS2 package for simulated robot motion, telemetry, and safety timeout.
- Create `ros2_ws/src/robot_gateway`: Python ROS2 package for HTTP health, WebSocket teleop, ROS2 subscriptions, ROS2 command publishing, and JSONL logging.
- Create `ros2_ws/src/robot_bringup`: ROS2 launch package that starts the gateway and simulated base together.
- Create `web_console/index.html`, `web_console/styles.css`, `web_console/app.js`: operational teleop UI.
- Create `docs/architecture/ros2-mac-demo.mmd`: Mermaid architecture diagram.
- Create `docs/demos/demo-template.md` and `docs/faults/fault-template.md`: reusable project record templates.

---

### Task 1: Project Scaffolding

**Files:**
- Create: `.gitignore`
- Create: `Makefile`
- Create: `README.md`
- Create: `docs/architecture/ros2-mac-demo.mmd`
- Create: `docs/demos/demo-template.md`
- Create: `docs/faults/fault-template.md`

- [ ] **Step 1: Create root support files**

Add `.gitignore` with ROS/Python/Docker demo ignores:

```gitignore
.DS_Store
__pycache__/
*.py[cod]
.pytest_cache/
.venv/
venv/
logs/*.jsonl
logs/*.db
ros2_ws/build/
ros2_ws/install/
ros2_ws/log/
```

Add `Makefile`:

```makefile
COMPOSE=docker compose -f docker/docker-compose.yml

.PHONY: build up down shell test clean

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up

down:
	$(COMPOSE) down

shell:
	$(COMPOSE) run --rm robot-demo bash

test:
	$(COMPOSE) run --rm robot-demo bash -lc "source /opt/ros/jazzy/setup.bash && colcon build --symlink-install && source install/setup.bash && colcon test --event-handlers console_direct+ && colcon test-result --verbose"

clean:
	rm -rf ros2_ws/build ros2_ws/install ros2_ws/log
```

- [ ] **Step 2: Create documentation**

Write `README.md` with the Mac Docker workflow, the `make build`, `make up`, and `make test` commands, and the note that real hardware safety must use independent hardware interlocks.

Write `docs/architecture/ros2-mac-demo.mmd` with the architecture from the approved design.

Write demo and fault templates using the formats from the planning outputs.

- [ ] **Step 3: Verify scaffolding**

Run: `find . -maxdepth 3 -type f | sort`

Expected: root files, docs, and plan/spec files are visible; no ROS package files exist yet.

- [ ] **Step 4: Commit**

```bash
git add .gitignore Makefile README.md docs/architecture/ros2-mac-demo.mmd docs/demos/demo-template.md docs/faults/fault-template.md
git commit -m "chore: add robotics demo scaffolding"
```

---

### Task 2: Dockerized ROS2 Environment

**Files:**
- Create: `docker/Dockerfile`
- Create: `docker/docker-compose.yml`
- Create: `docker/entrypoint.sh`

- [ ] **Step 1: Add Docker image**

Create `docker/Dockerfile`:

```dockerfile
FROM ros:jazzy-ros-base

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-c"]

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    python3-pip \
    python3-pytest \
    python3-rosdep \
    curl \
    git \
    vim \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --break-system-packages \
    fastapi \
    "uvicorn[standard]"

WORKDIR /workspace/ros2_ws

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]
```

- [ ] **Step 2: Add compose and entrypoint**

Create `docker/docker-compose.yml`:

```yaml
services:
  robot-demo:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    working_dir: /workspace/ros2_ws
    volumes:
      - ..:/workspace
    ports:
      - "8000:8000"
    environment:
      ROS_DOMAIN_ID: "42"
      PYTHONUNBUFFERED: "1"
      WEB_CONSOLE_DIR: /workspace/web_console
      ROBOT_LOG_DIR: /workspace/logs
    command: >
      bash -lc "source /opt/ros/jazzy/setup.bash &&
      colcon build --symlink-install &&
      source install/setup.bash &&
      ros2 launch robot_bringup demo.launch.py"
```

Create `docker/entrypoint.sh`:

```bash
#!/usr/bin/env bash
set -e

source /opt/ros/jazzy/setup.bash

if [ -f /workspace/ros2_ws/install/setup.bash ]; then
  source /workspace/ros2_ws/install/setup.bash
fi

exec "$@"
```

- [ ] **Step 3: Verify Docker file syntax**

Run: `docker compose -f docker/docker-compose.yml config`

Expected: compose prints the normalized `robot-demo` service without syntax errors.

- [ ] **Step 4: Commit**

```bash
git add docker/Dockerfile docker/docker-compose.yml docker/entrypoint.sh
git commit -m "chore: add dockerized ros2 environment"
```

---

### Task 3: Simulated Base Logic

**Files:**
- Create: `ros2_ws/src/simulated_base/package.xml`
- Create: `ros2_ws/src/simulated_base/setup.py`
- Create: `ros2_ws/src/simulated_base/setup.cfg`
- Create: `ros2_ws/src/simulated_base/resource/simulated_base`
- Create: `ros2_ws/src/simulated_base/simulated_base/__init__.py`
- Create: `ros2_ws/src/simulated_base/simulated_base/simulation.py`
- Create: `ros2_ws/src/simulated_base/test/test_simulation.py`

- [ ] **Step 1: Write failing tests for clamp and timeout**

Create `test/test_simulation.py` with tests that assert command limit clamping, timeout stop, and pose integration:

```python
from simulated_base.simulation import DifferentialBaseModel


def test_clamps_velocity_commands():
    model = DifferentialBaseModel(max_linear_mps=0.5, max_angular_rps=1.2)

    command = model.set_command(4.0, -9.0, now_s=1.0)

    assert command.linear_mps == 0.5
    assert command.angular_rps == -1.2


def test_stops_when_command_times_out():
    model = DifferentialBaseModel(command_timeout_s=0.25)
    model.set_command(0.4, 0.1, now_s=10.0)

    state = model.step(now_s=10.5)

    assert state.linear_mps == 0.0
    assert state.angular_rps == 0.0
    assert state.timed_out is True


def test_integrates_forward_motion():
    model = DifferentialBaseModel(command_timeout_s=5.0)
    model.set_command(0.5, 0.0, now_s=0.0)

    state = model.step(now_s=1.0)

    assert round(state.x_m, 3) == 0.5
    assert round(state.y_m, 3) == 0.0
    assert round(state.yaw_rad, 3) == 0.0
```

- [ ] **Step 2: Run tests and confirm failure**

Run: `PYTHONPATH=ros2_ws/src/simulated_base pytest ros2_ws/src/simulated_base/test/test_simulation.py -v`

Expected: FAIL because `simulated_base.simulation` does not exist.

- [ ] **Step 3: Implement pure simulation logic**

Create `simulation.py` with dataclasses `VelocityCommand`, `BaseState`, and class `DifferentialBaseModel`. Implement `set_command()`, `step()`, velocity clamping, timeout stop, simple x/y/yaw integration, battery drain, and yaw normalization.

- [ ] **Step 4: Add ROS2 package metadata**

Create `package.xml`, `setup.py`, `setup.cfg`, package `__init__.py`, and resource marker so `colcon build` can discover the package.

- [ ] **Step 5: Run tests and confirm pass**

Run: `PYTHONPATH=ros2_ws/src/simulated_base pytest ros2_ws/src/simulated_base/test/test_simulation.py -v`

Expected: three tests PASS.

- [ ] **Step 6: Commit**

```bash
git add ros2_ws/src/simulated_base
git commit -m "feat: add simulated base model"
```

---

### Task 4: Simulated Base ROS2 Node

**Files:**
- Create: `ros2_ws/src/simulated_base/simulated_base/node.py`
- Modify: `ros2_ws/src/simulated_base/setup.py`

- [ ] **Step 1: Add ROS node**

Create `node.py` with `SimulatedBaseNode`. It must subscribe to `/cmd_vel`, publish `/odom`, `/battery_state`, and `/diagnostics`, call `DifferentialBaseModel.step()` on a 20 Hz timer, and publish zero motion after timeout.

- [ ] **Step 2: Add console script**

Modify `setup.py` so entry points include:

```python
entry_points={
    "console_scripts": [
        "simulated-base = simulated_base.node:main",
    ],
},
```

- [ ] **Step 3: Verify package builds in Docker**

Run: `docker compose -f docker/docker-compose.yml run --rm robot-demo bash -lc "colcon build --symlink-install --packages-select simulated_base"`

Expected: build finishes without package errors.

- [ ] **Step 4: Commit**

```bash
git add ros2_ws/src/simulated_base
git commit -m "feat: add simulated base ros2 node"
```

---

### Task 5: Robot Gateway

**Files:**
- Create: `ros2_ws/src/robot_gateway/package.xml`
- Create: `ros2_ws/src/robot_gateway/setup.py`
- Create: `ros2_ws/src/robot_gateway/setup.cfg`
- Create: `ros2_ws/src/robot_gateway/resource/robot_gateway`
- Create: `ros2_ws/src/robot_gateway/robot_gateway/__init__.py`
- Create: `ros2_ws/src/robot_gateway/robot_gateway/state.py`
- Create: `ros2_ws/src/robot_gateway/robot_gateway/jsonl_logger.py`
- Create: `ros2_ws/src/robot_gateway/robot_gateway/app.py`

- [ ] **Step 1: Add state and logger units**

Create `state.py` with a thread-safe `RobotStateStore` that stores connection, command, odometry, battery, and diagnostics snapshots.

Create `jsonl_logger.py` with `JsonlLogger.write(event_type, payload)` that creates `logs/robot-events.jsonl` and writes one compact JSON object per line.

- [ ] **Step 2: Add FastAPI plus ROS bridge**

Create `app.py`. It must:

- Initialize `rclpy`.
- Publish `/cmd_vel`.
- Subscribe to `/odom`, `/battery_state`, and `/diagnostics`.
- Serve `/health`.
- Serve `/ws` for command and state messages.
- Publish zero velocity when WebSocket disconnects or receives `{"type":"estop"}`.
- Mount `/workspace/web_console` as static files.

- [ ] **Step 3: Add package metadata**

Create package metadata and set the console script:

```python
entry_points={
    "console_scripts": [
        "robot-gateway = robot_gateway.app:main",
    ],
},
```

- [ ] **Step 4: Verify package builds in Docker**

Run: `docker compose -f docker/docker-compose.yml run --rm robot-demo bash -lc "colcon build --symlink-install --packages-select robot_gateway"`

Expected: build finishes without package errors.

- [ ] **Step 5: Commit**

```bash
git add ros2_ws/src/robot_gateway
git commit -m "feat: add robot gateway"
```

---

### Task 6: Web Console

**Files:**
- Create: `web_console/index.html`
- Create: `web_console/styles.css`
- Create: `web_console/app.js`

- [ ] **Step 1: Build the static UI**

Create an operations-style dashboard with:

- Connection status.
- Direction controls.
- Speed slider.
- E-stop button.
- Odometry, battery, and diagnostics panels.
- Event strip for command and safety events.

- [ ] **Step 2: Wire WebSocket behavior**

Create `app.js` that connects to `/ws`, sends `cmd_vel` JSON messages while controls are active, sends stop on release, sends `estop` from the emergency button, and renders gateway state messages.

- [ ] **Step 3: Verify static files are present**

Run: `find web_console -maxdepth 1 -type f | sort`

Expected: `app.js`, `index.html`, and `styles.css`.

- [ ] **Step 4: Commit**

```bash
git add web_console
git commit -m "feat: add web teleop console"
```

---

### Task 7: Bringup Launch

**Files:**
- Create: `ros2_ws/src/robot_bringup/package.xml`
- Create: `ros2_ws/src/robot_bringup/setup.py`
- Create: `ros2_ws/src/robot_bringup/setup.cfg`
- Create: `ros2_ws/src/robot_bringup/resource/robot_bringup`
- Create: `ros2_ws/src/robot_bringup/robot_bringup/__init__.py`
- Create: `ros2_ws/src/robot_bringup/launch/demo.launch.py`

- [ ] **Step 1: Add launch package**

Create an ament Python package with `demo.launch.py` that launches:

```python
Node(package="simulated_base", executable="simulated-base", name="simulated_base")
Node(package="robot_gateway", executable="robot-gateway", name="robot_gateway")
```

- [ ] **Step 2: Verify full build**

Run: `docker compose -f docker/docker-compose.yml run --rm robot-demo bash -lc "colcon build --symlink-install"`

Expected: all three packages build.

- [ ] **Step 3: Commit**

```bash
git add ros2_ws/src/robot_bringup
git commit -m "feat: add robot demo bringup"
```

---

### Task 8: End-to-End Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run automated tests**

Run: `make test`

Expected: `simulated_base` tests pass and `colcon test-result --verbose` reports no failures.

- [ ] **Step 2: Run the demo stack**

Run: `make up`

Expected: container builds the workspace, starts `simulated_base`, starts `robot_gateway`, and exposes the web console on `http://localhost:8000`.

- [ ] **Step 3: Verify HTTP health**

Run: `curl -s http://localhost:8000/health`

Expected JSON includes `"ok":true`.

- [ ] **Step 4: Verify logs and docs**

Interact with the console, press E-stop, then inspect `logs/robot-events.jsonl`. It should include command and `estop` events.

Update `README.md` with any command adjustments discovered during verification.

- [ ] **Step 5: Commit**

```bash
git add README.md logs/.gitkeep
git commit -m "docs: add verified demo run notes"
```

---

## Self-Review

- Spec coverage: Dockerized ROS2 environment, workspace packages, simulated base, Web console, gateway, logging, safety timeout, docs, and verification all map to tasks above.
- Placeholder scan: no unfinished markers or open-ended implementation instructions remain.
- Type consistency: `simulated-base`, `robot-gateway`, `robot_bringup`, `/cmd_vel`, `/odom`, `/battery_state`, and `/diagnostics` names are consistent across tasks.
