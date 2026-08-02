# tf2_basics

Course worked examples for tf2. Not part of the running welding system, but the
concepts here are the ones the teaching node depends on, so they are worth
being able to reproduce from memory.

`tf2_basics.md` / `.pdf` in this directory are the original course handouts.

## Run them

```bash
# terminal 1 — publish the frames
ros2 launch tf2_basics basics_01.launch.xml     # map → base_link
ros2 launch tf2_basics basics_02.launch.xml     # map → base_link → my_new_frame

# terminal 2
ros2 run tf2_basics transform_01         # look transforms up
ros2 run tf2_basics pose_01              # transform a PoseStamped between frames
```

## What each one teaches

**`transform_example.py`** — the last of its three lookups asks for
`map → my_new_frame`, which **nobody publishes**. tf composes it from the two
transforms that were published. That is the whole reason the welding project
can ask for `base_link → marker_pose` without writing any matrix algebra.

**`pose_example.py`** — moving a `PoseStamped` from one frame into another.
This is exactly the operation the teaching node performs on every captured
point.

## Two traps, both fixed here, both worth remembering

**Look up at `Time()`, not at `now()`.** The zero time means "latest
available". The newest transform is always slightly in the past, so a lookup at
`now()` extrapolates into the future and raises — and the failure looks exactly
like a missing frame, which sends you hunting for the wrong bug.

**`header.stamp` needs `.to_msg()`.** `header.stamp` is a
`builtin_interfaces/Time` **message**; `rclpy.time.Time` is a different type.
Assigning one to the other raises `AssertionError` inside `rclpy`, some
distance from the line that caused it.

## Inspect the tree

```bash
ros2 run tf2_tools view_frames            # writes frames.pdf
ros2 run tf2_ros tf2_echo map base_link
ros2 topic echo /tf_static
```

## Dependency note

`pose_example.py` uses `tf_transformations`, which is not installed by default:

```bash
sudo apt install ros-jazzy-tf-transformations
```

The project code deliberately avoids this dependency — see
`welding_common/geometry.py` — but it is kept here because it is what the
course material teaches.
