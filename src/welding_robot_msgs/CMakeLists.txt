cmake_minimum_required(VERSION 3.8)
project(welding_robot_msgs)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(action_msgs REQUIRED)
find_package(rosidl_default_generators REQUIRED)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  # the following line skips the linter which checks for copyrights
  # comment the line when a copyright and license is added to all source files
  set(ament_cmake_copyright_FOUND TRUE)
  # the following line skips cpplint (only works in a git repo)
  # comment the line when this package is in a git repo and when
  # a copyright and license is added to all source files
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

# Order does not matter to rosidl - it resolves the dependency of
# WeldingPath.action on TrajectoryType.msg automatically because both are
# generated in the same call. Messages are listed first for readability.
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/TrajectoryType.msg"
  "action/WeldingPath.action"
  DEPENDENCIES
    geometry_msgs      # PoseStamped, used by the action goal
    std_msgs           # transitively required by geometry_msgs/Header
    action_msgs        # GoalInfo/GoalStatus, required by every action
)

# Export the runtime dependency so downstream packages that only link against
# the generated interfaces still pull in rosidl_default_runtime.
ament_export_dependencies(rosidl_default_runtime)

ament_package()
