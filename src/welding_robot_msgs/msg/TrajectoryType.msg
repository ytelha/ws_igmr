# One motion primitive for a single path segment.
#
# The values map directly onto the Pilz Industrial Motion Planner command
# names (PTP / LIN / CIRC), which is why the welding path can be expressed
# entirely as planner configuration instead of custom interpolation code.
#
# POINT_TO_POINT is deliberately 0 so that a zero-initialised (i.e. unset)
# TrajectoryType is a safe, always-plannable joint-space motion rather than
# an invalid value.

uint8 POINT_TO_POINT = 0        # Pilz "PTP"  - joint space, fastest, arbitrary Cartesian path
uint8 LINEAR = 1                # Pilz "LIN"  - straight line in Cartesian space (welding segments)
uint8 CIRCLE_WITH_CENTER = 2    # Pilz "CIRC" - arc, auxiliary pose is the circle CENTRE
uint8 CIRCLE_WITH_INTERIM = 3   # Pilz "CIRC" - arc, auxiliary pose lies ON the arc
uint8 HOME = 4                  # Move to the SRDF named state; the waypoint pose is ignored

uint8 value
