# ROS2 Mac Demo Environment Design

日期：2026-06-07

## 背景

当前机器只有 macOS，没有真实机器人硬件，也没有 Linux 主机。项目目标是先搭出一个贴近真实机器人系统的可运行 demo：Web 控制台发遥操作指令，ROS2 承担机器人中间件职责，模拟底盘节点反馈状态和日志。后续拿到硬件后，把模拟底盘替换成 MCU 串口桥接节点。

## 推荐方案

第一版采用 `macOS + Docker + Ubuntu 24.04 + ROS2 Jazzy`。

选择 Jazzy 的原因：

- Jazzy 是 ROS2 的受支持版本，Ubuntu 24.04 容器环境成熟。
- 对 demo 来说，稳定性和资料丰富度优先于追最新发行版。
- 后续升级到更新 ROS2 发行版时，主要替换 Docker 镜像和依赖安装脚本。

第一版不在 macOS 原生安装 ROS2，也不引入 Gazebo/RViz。先跑通工程链路，再逐步加重仿真和可视化能力。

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
ROS2 topic / service
  |
  +--> /cmd_vel -> simulated_base
  +<-- /odom
  +<-- /battery_state
  +<-- /diagnostics
  |
  v
JSONL 日志 / rosbag 数据记录
```

## 项目结构

```text
/Users/daydream/Documents/demo
  docker/
    Dockerfile
    docker-compose.yml
    entrypoint.sh
  ros2_ws/
    src/
      robot_msgs/
      simulated_base/
      robot_gateway/
  web_console/
  logs/
  docs/
    architecture/
    demos/
    faults/
    superpowers/specs/
  README.md
```

## 组件职责

`docker/` 负责提供可复现 Linux/ROS2 环境。第一版使用 ROS2 Jazzy 基础镜像，安装 Python 开发工具、colcon、pytest 和常用调试工具。

`robot_msgs` 定义项目内需要的自定义消息和服务。第一版尽量使用标准消息，如 `geometry_msgs/Twist`、`nav_msgs/Odometry`、`sensor_msgs/BatteryState`、`diagnostic_msgs/DiagnosticArray`，只有标准消息不够时再加自定义类型。

`simulated_base` 模拟双轮差速底盘。它订阅 `/cmd_vel`，内部用简单运动学积分生成 `/odom`，周期性发布电池和诊断状态，并实现断连停车。

`robot_gateway` 连接 Web 控制台和 ROS2。第一版提供 HTTP 健康检查和 WebSocket 遥操作接口，把前端速度指令转发成 `/cmd_vel`，并把机器人状态推给前端。

`web_console` 是浏览器遥操作界面。第一版需要有方向控制、速度限制、急停按钮、连接状态、里程计、电池和诊断面板。

`logs/` 存放本地运行日志。第一版使用 JSONL 记录遥操作命令、状态快照和安全事件；ROS2 rosbag 作为后续增强项预留。

## 数据流

1. 用户在 Web 控制台按方向键或按钮。
2. 前端通过 WebSocket 发送速度指令到 `robot_gateway`。
3. `robot_gateway` 发布 `geometry_msgs/Twist` 到 `/cmd_vel`。
4. `simulated_base` 消费 `/cmd_vel`，更新模拟位姿和状态。
5. `simulated_base` 发布 `/odom`、`/battery_state`、`/diagnostics`。
6. `robot_gateway` 订阅状态 topic，转发给 Web 控制台并写 JSONL 日志。

## 安全与异常处理

第一版必须实现软件层面的保守行为：

- WebSocket 断开后，`robot_gateway` 立即发布零速度。
- `simulated_base` 超过心跳超时时间未收到 `/cmd_vel`，自动停车。
- 急停按钮发布零速度，并记录 `estop` 事件。
- 输入速度在 gateway 侧和 simulated base 侧都做限幅。
- 容器启动失败、ROS2 节点异常退出时，开发脚本返回非零退出码。

真实硬件安全链路暂不实现，但 README 中要明确：未来急停、限位、watchdog 不能只依赖 Linux/ROS2。

## 测试与验证

第一版验收标准：

- `docker compose build` 可以构建开发环境。
- `docker compose up` 可以启动 ROS2 gateway、模拟底盘和 Web 控制台。
- 打开 Web 控制台后能看到连接状态。
- 点击或按键发送速度指令后，`/odom` 数值变化。
- 点击急停后，速度归零并写入 JSONL 日志。
- 停止 Web 控制台输入后，超时自动停车。
- 至少提供一个自动化测试覆盖模拟底盘的速度限幅和断连停车逻辑。

## 范围边界

第一版包含：

- Docker 化 ROS2 开发环境。
- ROS2 workspace 和基础 package。
- 模拟底盘节点。
- Web 遥操作控制台。
- Gateway 和 JSONL 日志。
- README、架构说明、Demo 记录模板。

第一版不包含：

- 真实电机、MCU、串口协议实现。
- Gazebo、RViz 或 3D 仿真。
- SLAM、导航、机械臂或猫咪管家业务。
- 云端部署和用户系统。

## 后续演进

拿到硬件后新增 `mcu_bridge` 包，订阅同一个 `/cmd_vel`，发布同样的 `/odom`、`/battery_state`、`/diagnostics`。这样 Web 控制台、日志和上层 ROS2 topic 不需要重写，只替换底盘实现。
