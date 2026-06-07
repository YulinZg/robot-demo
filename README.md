# Codex Robotics Lab

一个面向机器人系统工程的 demo 项目。当前阶段没有真实硬件，先用 macOS 上的 Docker 跑 Ubuntu 24.04 和 ROS2 Jazzy，搭出可遥操作的模拟移动底盘、Web 控制台、状态回传和日志链路。

## 当前目标

- 在 Mac 上用 Docker 获得稳定的 Linux/ROS2 开发环境。
- 用 Web 控制台发送速度指令。
- 用 ROS2 topic 连接 gateway 和模拟底盘。
- 发布 `/cmd_vel`、`/odom`、`/battery_state`、`/diagnostics`。
- 记录遥操作命令、状态和急停事件到 JSONL 日志。
- 为后续真实 MCU、串口、电机和传感器接入预留接口。

## 架构

```text
Mac 浏览器
  |
  v
Web 控制台
  |
  v
Docker 容器内的 Robot Gateway
  |
  v
ROS2 topic
  |
  +--> /cmd_vel -> simulated_base
  +<-- /odom
  +<-- /battery_state
  +<-- /diagnostics
```

## 环境要求

- macOS
- Docker Desktop 或兼容 Docker Compose 的容器运行时
- `make`

ROS2 不需要原生安装在 macOS 上。第一版 ROS2 运行在 Docker 容器内。

## 常用命令

```bash
make build
make up
make test
make shell
make down
```

启动后打开：

```text
http://localhost:8000
```

## 本机验证状态

当前代码已经通过不依赖 ROS2/Docker 的本地检查：

```bash
PYTHONPATH=ros2_ws/src/simulated_base python3 -m unittest ros2_ws/src/simulated_base/test/test_simulation.py -v
PYTHONPATH=ros2_ws/src/robot_gateway python3 -m unittest ros2_ws/src/robot_gateway/test/test_gateway_units.py -v
node --check web_console/app.js
```

如果运行 `make test` 或 `make up` 时看到 `docker: command not found`，说明 Mac 上还没有可用的 Docker CLI。安装 Docker Desktop 或 Colima 后，再执行：

```bash
make build
make test
make up
```

`make up` 成功后，浏览器打开 `http://localhost:8000`。

## 项目结构

```text
docker/        Docker 和 ROS2 容器入口
ros2_ws/       ROS2 workspace
web_console/   Web 遥操作控制台
logs/          本地事件日志
docs/          架构、demo 记录、故障复盘和实施文档
```

## 安全说明

当前是 simulation-only demo。软件急停、断连停车和速度限幅只用于开发验证。接入真实硬件后，急停、限位、watchdog、驱动器断电和人员安全必须由独立硬件链路保障，不能只依赖 Linux、ROS2 或 Web 控制台。

## 下一步

1. 跑通模拟底盘和 Web 遥操作链路。
2. 记录一次完整 demo：启动、移动、急停、日志复盘。
3. 有硬件后新增 `mcu_bridge`，替换 `simulated_base`。
