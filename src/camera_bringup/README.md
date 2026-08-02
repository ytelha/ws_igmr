# camera_bringup

Tasks 2 and 3: the webcam as a ROS 2 node, AprilTag detection on top of it, and
the transform that says where the camera sits in the robot cell.

```bash
ros2 launch camera_bringup webcam.launch.xml
ros2 launch camera_bringup track_apriltag.launch.xml
ros2 launch camera_bringup track_apriltag.launch.xml tag_id:=2 tag_size:=0.05
```

## Launch files

| File | What it starts |
|---|---|
| `webcam.launch.xml` | `usb_cam` with the cell calibration. RViz optional, **off by default** |
| `track_apriltag.launch.xml` | The above, plus `apriltag_node` and the `base_link → camera_holder` static transform |
| `frame_example.launch.xml` | A single static transform, kept as a teaching example |

`track_apriltag.launch.xml` **includes** `webcam.launch.xml`. Do not launch
both — you get two `usb_cam` nodes fighting over `/dev/video0`.

## Arguments

| Argument | Default | Meaning |
|---|---|---|
| `video_device` | `/dev/video0` | Find yours with `v4l2-ctl --list-devices` |
| `camera_name` | `narrow_stereo` | **Must match** `camera_name` inside the calibration YAML, or `usb_cam` refuses to load it |
| `camera_frame` | `camera_holder` | `frame_id` stamped into every image; tag poses are published relative to it |
| `image_width` / `image_height` | `640` / `480` | **Must match the resolution the calibration was taken at** — see below |
| `framerate` | `30.0` | |
| `pixel_format` | `yuyv` | |
| `tag_family` | `Standard41h12` | Must match the printed tag |
| `tag_size` | `0.025` | **Black square edge, in metres** |
| `tag_id` | `0` | |
| `tag_frame` | `marker_pose` | tf frame for the tag; the teaching node looks this name up |
| `rectify` | `false` | Insert `image_proc` between camera and detector |
| `camera_x/y/z`, `camera_roll/pitch/yaw` | `0, 0.815, 0.68, 3.14, 0, 1.57` | Camera mounting transform |
| `robot_base_frame` | `base_link` | Parent of the mounting transform |

## Three things that will cost you a day if you get them wrong

**`tag_size` is the edge of the black square, in metres.** It multiplies every
distance estimate. Get it wrong and every pose is off by the same factor — the
symptom is "the arm goes to roughly the right place, consistently wrong".

**Calibration is not optional, and it is not enough to have the file.**
`apriltag_ros` estimates pose from the `camera_info` intrinsics. With default
or missing intrinsics the numbers are geometrically meaningless —
plausible-looking, and wrong. `usb_cam` prints a warning when it cannot load
the calibration; read it. The brief says so explicitly: *"make sure that the
cam_node finds the camera calibration file (no warning in the terminal!)"*.

`camera_info_manager` rejects the file on **two** grounds, and this launch file
used to fall foul of both:

| Must match | `config/cam_calibration.yaml` | Launch argument |
|---|---|---|
| Camera name | `narrow_stereo` | `camera_name` |
| Resolution | `640` × `480` | `image_width` / `image_height` |

The defaults said `camera` at 1280×720, so the intrinsics were silently
discarded and every downstream pose was wrong — with the arm still moving
confidently to the wrong place. If you want 1280×720, **re-calibrate at that
resolution** and update the YAML; changing only the two launch numbers gives
you a sharper picture and worse geometry. `tools/check_workspace.py` (check
C14) now fails if these three ever drift apart again.

**The detector assumes a rectified image.** The default (`rectify:=false`)
feeds it `/image_raw`, which works but carries the lens distortion as an error
that grows towards the edges of the frame — accurate in the centre, wrong at
the corners, which is a maddening symptom to chase. Set `rectify:=true` once
`ros-jazzy-image-proc` is installed.

## Pinning the tag frame

```xml
<param name="tag.ids"    value="[$(var tag_id)]"/>
<param name="tag.frames" value="[$(var tag_frame)]"/>
```

Without this, `apriltag_ros` names each tag's frame after its detected id — so
changing the tag also changes the frame name, and the teaching node looks up a
frame that no longer exists. Pinning it means *"can you change the AprilTag?"*
is a command-line answer with no rebuild.

> If your `launch_ros` version does not infer the bracketed list type, move
> these two into a YAML params file and load it with `<param from="..."/>`.

## Validate before building on top of it

```bash
ros2 topic hz /image_raw                        # ~30 Hz
ros2 topic echo /camera_info --once             # non-zero k
ros2 topic echo /detections                     # your tag id
ros2 run tf2_ros tf2_echo base_link marker_pose # move the tag 10 cm → translation moves 10 cm
```

That last check is the one people skip. Perception errors found here are cheap;
found on Friday they are not.

## The camera mounting transform

The default values are carried over unchanged from the original lab setup.
**Re-measure them for your cell.** They are exposed as launch arguments
precisely so you never have to edit this file to do it.

The original used the deprecated positional form
(`x y z yaw pitch roll parent child`) — note that the rotation reads in the
opposite order to what most people assume. The named flags used now (`--roll`,
`--pitch`, `--yaw`, `--frame-id`, …) are the same rotation and cannot be
silently mis-ordered.
