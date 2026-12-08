import math
import time
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from aisd_msgs.msg import Hand
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from nav_msgs.msg import Odometry


class Move(Node):

    def __init__(self):
        super().__init__('move')

        # Movement parameters
        self.declare_parameter('linear_speed', 0.1)
        self.declare_parameter('reverse_speed', 0.1)
        self.declare_parameter('angular_speed', 0.3)
        self.declare_parameter('timeout', 0.5)

        # Orientation parameters
        self.declare_parameter('mode', 'robot')
        self.declare_parameter('pose_topic', '/turtle1/pose')
        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('turn_angle', 90.0)
        self.declare_parameter('angle_tolerance', 3.0)
        self.declare_parameter('pose_timeout', 0.5)

        self.linear_speed = self.get_parameter(
            'linear_speed').value

        self.reverse_speed = self.get_parameter(
            'reverse_speed').value

        self.angular_speed = self.get_parameter(
            'angular_speed').value

        self.timeout = self.get_parameter('timeout').value
        self.mode = self.get_parameter('mode').value

        self.turn_angle = math.radians(
            self.get_parameter('turn_angle').value
        )

        self.tolerance = math.radians(
            self.get_parameter('angle_tolerance').value
        )

        self.pose_timeout = self.get_parameter(
            'pose_timeout').value

        # Current movement state
        self.current_yaw = None
        self.target_yaw = None
        self.turn_completed = False
        self.current_gesture = Hand.STOP

        self.last_hand_time = 0.0
        self.last_pose_time = 0.0

        # Require neutral gesture after feedback failure
        self.rearm_required = True

        # Gesture subscriber
        self.subscription = self.create_subscription(
            Hand,
            'cmd_hand',
            self.hand_callback,
            1
        )

        # Velocity publisher
        self.vel_publisher = self.create_publisher(
            Twist, 'cmd_vel', 1
        )

        # Select orientation feedback source
        if self.mode == 'simulation':

            self.pose_subscription = self.create_subscription(
                Pose,
                self.get_parameter('pose_topic').value,
                self.pose_callback,
                qos_profile_sensor_data
            )

        elif self.mode == 'robot':

            self.odom_subscription = self.create_subscription(
                Odometry,
                self.get_parameter('odom_topic').value,
                self.odom_callback,
                qos_profile_sensor_data
            )

        else:
            raise ValueError('Invalid controller mode')

        # Movement and safety control loop
        self.create_timer(0.05, self.control_loop)

        self.get_logger().info(
            f'Directional controller ready: {self.mode}'
        )

    def normalize_angle(self, angle):

        return math.atan2(
            math.sin(angle),
            math.cos(angle)
        )

    def pose_callback(self, msg):

        if math.isfinite(msg.theta):
            self.current_yaw = msg.theta
            self.last_pose_time = time.monotonic()

    def odom_callback(self, msg):

        q = msg.pose.pose.orientation

        norm = math.sqrt(
            q.x*q.x + q.y*q.y +
            q.z*q.z + q.w*q.w
        )

        if not math.isfinite(norm) or norm < 1e-8:
            return

        x = q.x / norm
        y = q.y / norm
        z = q.z / norm
        w = q.w / norm

        # Convert quaternion into yaw
        siny = 2.0 * (w*z + x*y)
        cosy = 1.0 - 2.0 * (y*y + z*z)

        self.current_yaw = math.atan2(siny, cosy)
        self.last_pose_time = time.monotonic()

    def feedback_ready(self):

        return (
            self.current_yaw is not None
            and time.monotonic() - self.last_pose_time
            <= self.pose_timeout
        )

    def stop(self):

        self.current_gesture = Hand.STOP
        self.target_yaw = None
        self.turn_completed = False

        self.vel_publisher.publish(Twist())

    def hand_callback(self, msg):

        now = time.monotonic()

        if now - self.last_hand_time > self.timeout:
            self.rearm_required = True
            self.stop()

        self.last_hand_time = now

        gesture = msg.gesture

        valid = [
            Hand.FORWARD,
            Hand.BACKWARD,
            Hand.LEFT,
            Hand.RIGHT
        ]

        # Immediate stop
        if not msg.hand_detected or gesture not in valid:

            self.stop()

            if self.feedback_ready():
                self.rearm_required = False

            return

        # Do not move without fresh orientation data
        if not self.feedback_ready():

            self.rearm_required = True
            self.stop()
            return

        if self.rearm_required:
            self.stop()
            return

        # Initialize only when the gesture changes
        if gesture != self.current_gesture:

            self.current_gesture = gesture
            self.target_yaw = None
            self.turn_completed = False

            if gesture == Hand.LEFT:

                self.target_yaw = self.normalize_angle(
                    self.current_yaw + self.turn_angle
                )

                self.get_logger().info('Turning LEFT')

            elif gesture == Hand.RIGHT:

                self.target_yaw = self.normalize_angle(
                    self.current_yaw - self.turn_angle
                )

                self.get_logger().info('Turning RIGHT')

            elif gesture == Hand.FORWARD:

                self.get_logger().info('Moving FORWARD')

            elif gesture == Hand.BACKWARD:

                self.get_logger().info('Moving BACKWARD')

    def control_loop(self):

        now = time.monotonic()

        # Gesture communication safety
        if now - self.last_hand_time > self.timeout:

            if not self.rearm_required:
                self.get_logger().warning(
                    'Gesture timeout: STOP'
                )

            self.rearm_required = True
            self.stop()
            return

        # Orientation feedback safety
        if not self.feedback_ready():

            if not self.rearm_required:
                self.get_logger().warning(
                    'Orientation timeout: STOP'
                )

            self.rearm_required = True
            self.stop()
            return

        twist = Twist()

        if self.rearm_required:
            self.vel_publisher.publish(twist)
            return

        if self.current_gesture == Hand.FORWARD:

            twist.linear.x = self.linear_speed

        elif self.current_gesture == Hand.BACKWARD:

            twist.linear.x = -self.reverse_speed

        elif self.current_gesture in (
            Hand.LEFT, Hand.RIGHT
        ):

            if self.target_yaw is None:
                self.stop()
                return

            if not self.turn_completed:

                error = self.normalize_angle(
                    self.target_yaw - self.current_yaw
                )

                if abs(error) <= self.tolerance:

                    self.turn_completed = True

                    self.get_logger().info(
                        'Turn completed. Moving straight.'
                    )

                else:

                    # Slow down near the target angle
                    speed = min(
                        self.angular_speed,
                        abs(error) * 1.5
                    )

                    twist.angular.z = math.copysign(
                        speed, error
                    )

            # Move straight after completing the turn
            if self.turn_completed:

                twist.linear.x = self.linear_speed
                twist.angular.z = 0.0

        self.vel_publisher.publish(twist)


def main(args=None):

    rclpy.init(args=args)
    move = Move()

    try:
        rclpy.spin(move)

    except KeyboardInterrupt:
        pass

    finally:

        if rclpy.ok():
            move.stop()

        move.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
