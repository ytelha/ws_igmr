# TF2 Tutorial

This guide is a quick introduction into tf and general concepts of working with frames, transformations and poses.

## Static Transforms

Frames are always described with respect to a parent frame. If the pose (position + orientation) relative to the parent frame does not change, use the static transform publisher:

    ros2 launch tf2_basics basic_01.launch

The launch file starts rviz (with a specific config) and the node *static_transform_publisher*. Run the following command to check what arguments can be supplied. 

```bash
$ ros2 run tf2_ros static_transform_publisher  -h
```
---
```xml
<node pkg="tf2_ros" exec="static_transform_publisher" args="--frame-id map --child-frame-id base_link --x 0.2 --y 0.3 --z 0.4 --roll 0 --pitch 0 --yaw 0"/>
```

The rviz widget **TF** was already added to the *Displays Panel*. You can see both frames and the transformation of *base_link* based on the origin frame called *map*.

<img src="_doc/static-transform.png" title="1 static transform" width="350">

While still having the launch file activate, add another frame called **my_new_frame** that is based on **base_link**:

```bash
$ ros2 run tf2_ros static_transform_publisher --x -0.5 --y 0.4 --z -0.5 --yaw 3.1415 --frame-id base_link --child-frame-id my_new_frame
```

> Important : Unspecified arguments defaults to 0. Don't mix quternions(qx, qy, qz, qw) and euler angles(roll, pitch, yaw)

The following setup will show up:

<img src="_doc/static-transform-2.png" title="2 static transforms" width="350" >

As you can see, there are 2 transformations (2 arrows). Now we want to make some transformations (in a node) with these frames. The current setup is also available in the launch file *basic_02.launch*.

## Transformations beween frames

Use the previous created tf setup:

    ros2 launch tf2_basics basic_02.launch

For a better visualization of the frame's dependencies, one could use rqt:

    ros2 run rqt_tf_tree rqt_tf_tree 

<img src="_doc/rqt-tf-tree.png" title="TF visualization with tf tree" width="350" >

Now launch *transform_01.py*:

```bash
$ ros2 run tf2_basics transform_01
```
You get a print with these 3 transforms:

- *map* -> *base_link*
- *base_link* -> *my_new_frame*
- *map* -> *my_new_frame*

The last transformation was not initially defined by us but is obviously totally defined by the chain *map* -> *base_link* -> *my_new_frame* and therefore can be calculated.

The key lines in *transform_example.py* are:

```python3
tf_buffer = tf2_ros.buffer.Buffer(cache_time=rclpy.time.Duration(seconds=5))
listener = tf2_ros.transform_listener.TransformListener(buffer=tf_buffer, node=tf_node)
future=tf_buffer.wait_for_transform_async("map", "base_link", rclpy.time.Time())
rclpy.spin_until_future_complete(tf_node, future=future)
```

The returned value is a future object that runs until the transform is available in the tf tree. A transform consist of translation and rotation from a bas reference frame (usually named as map or world)  to a point of interest or another reference frame. You can see the transform message definition here: [Transform](https://docs.ros2.org/latest/api/geometry_msgs/msg/Transform.html) and [TransformStamped](https://docs.ros2.org/latest/api/geometry_msgs/msg/TransformStamped.html)

### Hints

-  There need to pass some fraction of a second between the creation of the buffer/ listener and the *lookup_transform()* - call, because the buffer needs to catch some published transforms first. Remember the frequency argument of the *static_transform_publisher*?. Here were had used blocking method which will wait until the transform is available. But there are other ways to get the same result.
- If you are not sure about whether the transforms exists, you can check it prior to *lookup_transform* with *can_transform()*.
- Initialize the buffer/ listener once at the beginning and not for every transformation.

## Pose

If you have your frames setup correctly, you can describe poses w.r.t frames. A [pose](https://docs.ros2.org/latest/api/geometry_msgs/msg/Pose.html) consists of a *Point* and a *Quaternion*. A pose itself is not really useful - you need to mention to which frame the pose relates to. This means, which position and which orientation has the desired object relative to a given frame. [PoseStamped](https://docs.ros2.org/latest/api/geometry_msgs/msg/PoseStamped.html) does this by including a header. The frame is defined in *header.frame_id*.

So, execute these commands:

```bash 
$ ros2 launch tf2_basics basic_02.xml
$ ros2 run tf2_basics pose_01
```

Based on the two prints you can see the difference before and after the pose transformation. Keep in mind, that the pose didn't translate or rotate in any way, the desried pose just gets described by other frame (relative to other frames).

## publish transforms

Its possible to publish transforms to the tf-stack, thus making the frames visible in rviz (if TF widget is active).

```python
tf_broadcaster = tf2_ros.transform_broadcaster.TransformBroadcaster()

transform = TransformStamped()

transform.transform = ...
transform.child_frame_id = ...
transform.header = ...

tf_broadcaster.sendTransform(transform)
```
To do this, you need to generate a TransformStamped-object [(geometry_msgs.msg.TransformStamped)](https://docs.ros2.org/latest/api/geometry_msgs/msg/TransformStamped.html) containing the relevant information. **Child_frame_id** is the name of the new frame, **transform** defines the translation/ rotation relative to the frame defined in header.  
Note all dimensions are in meters. To learn more the coordinate system convention check out this [link](https://www.ros.org/reps/rep-0103.html)