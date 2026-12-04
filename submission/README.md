# 四题提交证据

`main` / `final-submission` 均包含以下材料。运行产物原始目录在 `runs/`（被 `.gitignore` 忽略），这里保留提交所需的结果表、日志和图。

| 任务 | 关键结果 | 目录 |
| --- | --- | --- |
| 一 录包换源 | 116/116 按 `header.stamp` 配对；帧 80/94/104 检测数 1/0/1 | [task01](task01) |
| 二 参数配置 | debug 允许缺省与运行改参；competition 全量校验且阈值只读 | [task02](task02) |
| 三 快照与复查 | 无帧失败、有帧保存标注图；动作 SUCCEEDED / CANCELED | [task03](task03) |
| 四 实时性与复盘 | latest 76/76 有效 P95 85.03 ms；B 66/66 P95 84.77 ms | [task04](task04) |

## 任务一

- `frames_80_94_104.png`：第 80、94、104 帧的原图与重生成检测标注
- `graph.png`：`rosbag2_player → detector → preview/recorder` 节点话题图
- `detections_80_94_104.json`：三帧检测消息内容
- `compare.txt`：与参考检测的配对结果
- `nodes.txt`、`topics.txt`、`node_info.txt`、`topic_info.txt`：运行时接口
- `launch.log`、`record.log`

核对结果：

```text
Raw stamps without detections messages: original=0, replay=0
Result stamps without recorded raw frame: original=0, replay=0
Paired stamps: 116, empty/non-empty mismatches: 0
Maximum paired box coordinate/size difference: 0 px
```

## 任务二

- `summary.txt`：校验矩阵与改参记录
- `param.log`、`launch.log`、`debug_frame80.csv`、`debug_frame80.json`：debug 阈值 0.58 → 1.0
- `competition/`：比赛配置正例、第 80 帧检测、运行时锁定拒绝
- `explicit_default/`：部分合法值在 debug 下启动成功
- `rejections/`：错误节点名、错误类型、缺参、文件缺失的启动前拒绝日志

改参前后第 80 帧：

```text
before  detections=1  box=[108,82,60,60]
after   detections=0  box=[]
```

## 任务三

- `service.log`：无帧 `success=false`；有帧 `success=true` 并报告路径
- `snapshot_1796172158827320588.png`：第 79 帧的标注图，含绿色检测圈
- `review_success.log`：30 帧，`SUCCEEDED`，`detections=6`
- `review_cancel.log`：取消后 `CANCELED`，统计只含已处理帧
- `summary.txt`、`launch.log`

## 任务四

- `results.csv`、`summary.txt`：A fifo、A latest、B latest 汇总
- `task04_a_fifo/`、`task04_a_latest/`、`task04_b_latest/`：各组的 `summary.csv`、`missing_raw.csv`、`launch.log`
- `pause/`：暂停 2 秒的精确时间与状态日志
- `pause_timeline.csv`、`pause_timeline.json`：`STALE`、`STREAM_LOST`、恢复时间线
- 顶层 [`task04-metrics.csv`](task04-metrics.csv)：按模板填写的三行结果

| 片段 | 策略 | 处理/跳过 | 有效结果 | 帧龄 P95 | 原图缺录 |
| --- | --- | --- | --- | --- | --- |
| A | fifo | 85/31 | 1/85 | 472.7 ms | 0 |
| A | latest | 76/40 | 76/76 | 85.03 ms | 0 |
| B | latest | 66/35 | 66/66 | 84.77 ms | 0 |

暂停 2.003 s：`STALE` +87.72 ms，`STREAM_LOST` +488.54 ms，恢复后 +8.67 ms 收到新结果。
