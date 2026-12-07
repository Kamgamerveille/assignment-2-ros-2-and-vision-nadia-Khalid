
import math
import time
import rclpy

from rclpy.node import Node
from aisd_msgs.msg import Hand
from geometry_msgs.msg import Twist


class Move(Node):

    def __init__(self):
        super().__init__('move')

        # Declare configurable ROS 2 parameters
        self.declare_parameter('linear_speed', 0.1)
        self.declare_parameter('angular_speed', 0.3)
        self.declare_parameter('left_threshold', 0.45)
        self.declare_parameter('right_threshold', 0.55)
        self.declare_parameter('safety_timeout', 0.5)
        self.declare_parameter('velocity_topic', 'cmd_vel')

        # Retrieve parameter values
        self.linear_speed = self.get_parameter(
            'linear_speed').value

        self.angular_speed = self.get_parameter(
            'angular_speed').value

        self.left_threshold = self.get_parameter(
            'left_threshold').value

        self.right_threshold = self.get_parameter(
            'right_threshold').value

        self.safety_timeout = self.get_parameter(
            'safety_timeout').value

        self.velocity_topic = self.get_parameter(
            'velocity_topic').value

        # Subscribe to hand information
        self.subscription = self.create_subscription(
            Hand,
            'cmd_hand',
            self.listener_callback,
            10
        )

        # Publish movement commands
        self.vel_publisher = self.create_publisher(
            Twist,
            self.velocity_topic,
            10
        )

        # Initialize safety timeout
        self.last_hand_time = time.monotonic()
        self.create_timer(0.1, self.check_timeout)

        self.get_logger().info(
            f'Motion controller ready: {self.velocity_topic}'
        )

    def listener_callback(self, msg):

        self.last_hand_time = time.monotonic()

        angle = 0.0
        linear = 0.0

        # Preserve the existing gesture activation logic
        if (
            msg.xpinky == 1.0
            and math.isfinite(msg.xindex)
            and 0.0 <= msg.xindex <= 1.0
        ):

            if msg.xindex > self.right_threshold:
                self.get_logger().info('right')
                angle = -self.angular_speed
                linear = self.linear_speed

            elif msg.xindex < self.left_threshold:
                self.get_logger().info('left')
                angle = self.angular_speed
                linear = self.linear_speed

            else:
                self.get_logger().info('forward')
                linear = self.linear_speed

        else:
            self.get_logger().info('stop')

        # Create and publish movement commands
        twist = Twist()
        twist.linear.x = linear
        twist.angular.z = angle

        self.vel_publisher.publish(twist)

    def check_timeout(self):

        # Stop if hand messages are no longer received
        elapsed = time.monotonic() - self.last_hand_time

        if elapsed > self.safety_timeout:
            self.vel_publisher.publish(Twist())


def main(args=None):

    rclpy.init(args=args)

    move = Move()

    try:
        rclpy.spin(move)

    except KeyboardInterrupt:
        pass

    finally:
        if rclpy.ok():
            move.vel_publisher.publish(Twist())

        move.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
