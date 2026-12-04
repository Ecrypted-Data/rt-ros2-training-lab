from ament_index_python.packages import get_package_share_directory
from ball_vision.config import ConfigError, validate_config
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from pathlib import Path


def arg(name, value_type):
    return ParameterValue(LaunchConfiguration(name), value_type=value_type)


def launch_setup(context):
    config = LaunchConfiguration("config").perform(context)
    profile = LaunchConfiguration("profile").perform(context)
    try:
        validate_config(config, profile)
    except ConfigError as error:
        raise RuntimeError(f"Invalid ball_vision configuration: {error}") from error

    trace_dir = arg("trace_dir", str)
    bag_mode = PythonExpression(["'", LaunchConfiguration("bag"), "' != ''"])
    return [
        ExecuteProcess(
            cmd=["ros2", "bag", "play", LaunchConfiguration("bag"),
                 "--topics", "/camera/image_raw", "--rate", LaunchConfiguration("bag_rate"),
                 "--delay", LaunchConfiguration("bag_delay"), "--disable-keyboard-controls"],
            condition=IfCondition(bag_mode), output="screen"),
        Node(package="ball_vision", executable="video_source", output="screen",
             condition=UnlessCondition(bag_mode),
             parameters=[{"video": arg("video", str), "fps": arg("fps", float),
                          "paused": arg("paused", bool), "loop": arg("loop", bool),
                          "trace_dir": trace_dir}]),
        Node(package="ball_vision", executable="detector", output="screen",
             parameters=[LaunchConfiguration("config"), {
                 "subscription_depth": arg("subscription_depth", int),
                 "pending_policy": arg("pending_policy", str),
                 "simulated_delay_ms": arg("simulated_delay_ms", int),
                 "profile": arg("profile", str),
                 "trace_dir": trace_dir,
             }]),
        Node(package="ball_vision", executable="preview", output="screen",
             parameters=[{"valid_age_ms": arg("valid_age_ms", float), "trace_dir": trace_dir,
                          "use_live_age": arg("use_live_age", bool),
                          "snapshot_input": arg("snapshot_input", bool),
                          "snapshot_dir": arg("snapshot_dir", str)}]),
        Node(package="ball_vision", executable="review", output="screen",
             condition=IfCondition(LaunchConfiguration("review"))),
    ]


def generate_launch_description():
    default_config = str(Path(get_package_share_directory("ball_vision")) / "config/debug.yaml")
    args = {
        "video": "", "bag": "", "bag_rate": "1.0", "bag_delay": "5.0", "config": default_config,
        "profile": "debug",
        "paused": "false", "loop": "true", "fps": "30.0", "trace_dir": "",
        "subscription_depth": "10", "pending_policy": "inline", "simulated_delay_ms": "0",
        "valid_age_ms": "100.0", "use_live_age": "true",
        "snapshot_input": "false", "snapshot_dir": "runs/snapshots", "review": "false",
    }
    return LaunchDescription([
        *[DeclareLaunchArgument(key, default_value=value) for key, value in args.items()],
        OpaqueFunction(function=launch_setup),
    ])
