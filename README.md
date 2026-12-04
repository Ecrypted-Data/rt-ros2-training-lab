# ROS 2 基础练习

## 我的提交（main）

四题均已完成并实测，提交链：`35fa972`（任务一）→ `8377d25`（任务二）→ `7827977`（任务三）→ `c7a5bca`（任务四）。复跑命令与明细见文末 **复跑命令与验收明细**。

| 任务 | 关键验收结果 |
| --- | --- |
| 一　录包换源 | 116 条原图与 116 条检测全部按 `header.stamp` 配对；帧 80/94/104 的 `detections` 为 1/0/1 |
| 二　参数配置 | debug 允许部分覆盖并运行改参；competition 要求全量参数且阈值只读；第 80 帧改参后 1→0 |
| 三　快照与复查 | 无帧 `success=false`；有帧保存 416×300 标注图；动作 30 帧 `SUCCEEDED`，取消 `CANCELED` |
| 四　实时性与复盘 | latest 76/76 有效，P95 85.03 ms；B 片段 66/66，P95 84.77 ms；原图缺录 0 |

![任务一验收帧：80、94、104](submission/task01/frames_80_94_104.png)

![任务三保存的标注图](submission/task03/snapshot_1796172158827320588.png)

完整日志、图、结果表见 **[submission/](submission/README.md)**。

---

## 题目说明

配合 RT 视觉组 《ROS 2 基础》 使用。四题共用一个工作空间，各自从下列起点复跑。实验产物放在 `runs/`，提交的配置、代码和验收摘要按题号整理。

## 从干净工作空间开始

使用 WSL Ubuntu 24.04、ROS 2 Jazzy 和系统 Python。先退出上一课的 Python 虚拟环境。在个人 Fork 中建立工作分支，以下命令均从仓库根目录开始。

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths ros2_ws/src --ignore-src -r -y
cd ros2_ws
colcon build --symlink-install
cd ..
source ros2_ws/install/setup.bash

ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4"
```

缺少工具时可用 APT 安装 `python3-rosdep` 和 `python3-colcon-common-extensions`。首次使用 rosdep 时先运行 `sudo rosdep init`，再运行 `rosdep update --rosdistro jazzy`。图形巡检可用 `ros-jazzy-rqt-graph` 和 `ros-jazzy-rqt-image-view`。每个新终端先加载本工作空间的 `install/setup.bash`。如果与别的实验互相发现，给本实验所有终端使用相同、独立的 `ROS_DOMAIN_ID`，结束一题后停止本题节点再开下一题。

## 任务一　替换视觉链路的输入源

上面的启动入口已经提供视频模式。预置录包为 `assets/reference_bag`，其中包含片段 A 的原图和参考检测结果。用 `ros2 bag info assets/reference_bag` 查看话题。回放只提供原图，重新生成的检测结果另录成一个 MCAP 包，可用下列脚本核对。

```bash
python3 ros2_ws/scripts/compare_replay.py assets/reference_bag runs/replay_results
```

接口约定为 `/camera/image_raw` 的 `sensor_msgs/msg/Image` 和 `/ball/detection` 的 `vision_msgs/msg/Detection2DArray`，供图和检测结果使用同一份源图时间戳与坐标系名。回放的历史时间戳仍用于配对，回放模式可通过预览节点的 `use_live_age` 参数关闭实时年龄判定。

片段 A 从 0 数帧，验收帧为 80、94、104。三帧分别对应球可见、完全出画、重新入画。视频顺序播放时可降低 `fps` 观察，录包可降低回放倍率。第 94 帧仍应有对应检测消息，且 `detections` 为空。实际证据以检测消息为准。

## 任务二　参数配置错误的检测与诊断

基线阈值为 `minimum_fill: 0.58`，使用包内 `config/debug.yaml`。从以下入口加载指定文件：

```bash
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" config:="$PWD/cases/params/explicit_default.yaml"
```

`cases/params/` 提供显式合法值、节点名错配、类型错误三份验收输入。比赛与调试配置的区分、校验与入口由你实现。运行时验证用片段 A 第 80 帧，把调试阈值从 `0.58` 改成浮点数 `1.0`，核对改动前后该帧的检测行为。

## 任务三　保存训练快照与复查录像

启动时暂停供图，可先验证没有图像的情况。预览节点已接好标注图像缓存，预期服务为 `/preview/save_snapshot`，类型为 `std_srvs/srv/Trigger`。

```bash
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" paused:=true snapshot_input:=true review:=true
```

需要生成画面时将 `/video_source` 的 `paused` 改为 `false`。快照放在 `runs/snapshots/`，成功应答应报告保存路径。动作的两个起始用例：

```bash
ros2 run ball_vision review_client "$PWD/assets/reference_bag" --start-frame 75 --frame-count 30
ros2 run ball_vision review_client "$PWD/assets/reference_bag" --start-frame 15 --frame-count 90 --cancel-after 0.5
```

动作帧号从 0 开始。两次终态分别应为 `SUCCEEDED` 和 `CANCELED`，取消时的统计只覆盖已经处理的帧。

## 任务四　验证预览实时性与复盘完整性

运行基线前停止其他视觉链路。基线为图像订阅深度 1、Best Effort，节点内部按到达顺序保留最多 10 个待处理帧。输入为 30 FPS，实际处理不足 50 ms 时补足到 50 ms。

```bash
python3 ros2_ws/scripts/benchmark.py assets/clip_a.mp4 runs/task04_a_fifo --policy fifo --valid-age-ms 100
```

工具等待录包发现原图和检测两个话题后才启动供图。每次运行用一个新目录。选用最新待处理帧方案时，补齐节点内部策略，并用同一工具的 `--policy latest` 测量。两组的输入、负载、QoS 和有效期限一致。片段 B 复验沿用在 A 上选定的设置，按题面保留失败结果。

`summary.csv` 汇总源端发布、处理、跳过、有效结果、年龄 P95、原图入包和缺录数量。`missing_raw.csv` 列出具体缺录源帧；`launch.log` 留有实际队列设置与预览状态。帧龄 P95 仅按预览收到的结果计算。暂停恢复用循环播放的链路单独观察，暂停两个实时时钟秒，并核对 `STALE`、`STREAM_LOST` 和新结果恢复。

## 素材与提交

[素材说明与来源](assets/README.md)列出两段输入、验收帧和录包构成。不要提交 `build/`、`install/`、`log/` 或运行时生成的录包。可用 [测量记录表](submission/task04-metrics.csv)填写 A 的两组和 B 的复验。修改个人 README，列出你提交的四题入口和复跑参数。

节点框架源于 RT 视觉组 [篮球检测 ROS 2 示范](https://github.com/Ecrypted-Data/rt-basketball-output-lab/tree/bf48abf5de2e0d5f32d2bb0fd86c30b7080580d9/ros2_ws)。本仓库使用另两段录像和相应的起始配置。

## 复跑命令与验收明细

### 任务一　录包输入

`ball_pipeline.launch.py` 新增 `bag`、`bag_rate`、`bag_delay` 和 `use_live_age` 参数。给出 `bag` 时不再启动 `video_source`，改由 `ros2 bag play` 只回放 `/camera/image_raw`，检测结果另行录制：

```bash
# 终端 1：先开始录制，等待 /ball/detection
rm -rf runs/replay_results
ros2 bag record -s mcap -o runs/replay_results /ball/detection
# 终端 2：只提供原图，关闭实时年龄判定
ros2 launch ball_vision ball_pipeline.launch.py \
  bag:="$PWD/assets/reference_bag" use_live_age:=false
# 回放结束后 Ctrl-C 两个终端，再核对
python3 ros2_ws/scripts/compare_replay.py assets/reference_bag runs/replay_results
```

验收结果：116 条原图与 116 条检测按 `header.stamp` 全部配对，空/非空不一致 0，框坐标差 0 px；第 80、94、104 帧的 `detections` 分别为 1、0、1，图与检测的 `header.frame_id` 均为 `camera_optical_frame`。第 94 帧仍有检测消息，只是 `detections` 为空。

### 任务二　参数配置

`config` 指定参数文件，`profile` 选择 `debug`（默认）或 `competition`。启动前由 `ball_vision.config.validate_config` 校验：

- 两种 profile 都拒绝文件缺失、YAML 解析失败、节点名不是 `detector`、未知参数、类型错误和越界值。
- `debug` 允许只写部分参数，缺省项使用包内默认值；检测阈值可在运行时修改。
- `competition` 要求五个检测参数全部显式给出；启动后检测阈值参数只读。

```bash
# 调试：显式合法值的部分覆盖，其余使用默认值
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" \
  config:="$PWD/cases/params/explicit_default.yaml" profile:=debug
# 比赛：完整配置，运行时阈值只读
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" \
  config:="$PWD/ros2_ws/src/ball_vision/config/competition.yaml" profile:=competition
# 运行中修改调试阈值
ros2 param set /detector minimum_fill 1.0
```

验收：`minimum_fill=0.58` 时第 80 帧 `detections=1`（中心 108,82，60×60）；运行时改为 `1.0` 后同一帧 `detections=0`。`wrong_node.yaml`、`wrong_type.yaml` 以及比赛模式下缺参的 `explicit_default.yaml` 均在启动前退出。

### 任务三　保存快照与复查录像

预览节点新增 `/preview/save_snapshot`（`std_srvs/srv/Trigger`），把最近一帧带标注的 `/ball/debug_image` 写入 `snapshot_dir`（默认 `runs/snapshots/`）；成功响应的 `message` 给出绝对路径，没有缓存图像时返回 `success=false`。

```bash
ros2 launch ball_vision ball_pipeline.launch.py video:="$PWD/assets/clip_a.mp4" \
  paused:=true snapshot_input:=true review:=true

# 尚未取消暂停：无帧失败
ros2 service call /preview/save_snapshot std_srvs/srv/Trigger "{}"
# 生成画面后：保存标注图
ros2 param set /video_source paused false
ros2 service call /preview/save_snapshot std_srvs/srv/Trigger "{}"

ros2 run ball_vision review_client "$PWD/assets/reference_bag" --start-frame 75 --frame-count 30
ros2 run ball_vision review_client "$PWD/assets/reference_bag" --start-frame 15 --frame-count 90 --cancel-after 0.5
```

验收：无帧时 `success=False` 并提示先取消暂停；有帧时 `success=True` 并报告 `runs/snapshots/snapshot_<stamp>.png`（本次为第 79 帧，416×300，含绿色检测圈）。动作请求 30 帧终态 `SUCCEEDED`，`frames=30; detections=6`；取消用例终态 `CANCELED`，只统计已处理帧（本次 `frames=22; detections=0`）。

### 任务四　预览实时性与复盘完整性

检测器的 `pending_policy:=latest` 使用容量 1 的待处理槽，新帧到达时替换尚未开始的旧帧；`fifo` 保留最多 10 帧并按到达顺序处理。两组使用相同的 30 FPS、50 ms 处理延迟、订阅深度 1、Best Effort 和 100 ms 有效期：

```bash
python3 ros2_ws/scripts/benchmark.py assets/clip_a.mp4 runs/task04_a_fifo --policy fifo --valid-age-ms 100
python3 ros2_ws/scripts/benchmark.py assets/clip_a.mp4 runs/task04_a_latest --policy latest --valid-age-ms 100
python3 ros2_ws/scripts/benchmark.py assets/clip_b.mp4 runs/task04_b_latest --policy latest --valid-age-ms 100
```

| 片段 | 策略 | 处理/跳过 | 有效结果 | 帧龄 P95 | 原图入包/缺录 |
| --- | --- | --- | --- | --- | --- |
| A | fifo | 85/31 | 1/85 | 472.7 ms | 116/0 |
| A | latest | 76/40 | 76/76 | 85.03 ms | 116/0 |
| B | latest | 66/35 | 66/66 | 84.77 ms | 101/0 |

选择 `latest`：实时预览的 100 ms 有效期内全部结果有效，P95 从 472.7 ms 降到 85.03 ms；代价是跳过更多帧，但原图仍完整入包，复盘完整性不受影响。片段 B 复验保持相同结论，`raw_missing=0`。

暂停恢复用循环播放链路单独观察，暂停 2.003 s：暂停后约 88 ms 进入 `STALE`，约 489 ms 进入 `STREAM_LOST`；恢复后约 9 ms 收到新结果并回到 `NO_DETECTION`。源帧时间戳间隙 2.033 s。
