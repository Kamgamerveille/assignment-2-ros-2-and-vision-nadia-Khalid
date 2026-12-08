#!/usr/bin/env python3

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node


class SpeakClient(Node):

    def __init__(self):
        super().__init__('speak_client')

        self.cli = self.create_client(Speak, 'speak')

        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info(
                'Service not available, waiting again...'
            )

        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            10
        )

        self.get_logger().info('SpeakClient ready')

    def listener_callback(self, msg):

        words = msg.data.strip()

        if not words:
            return

        self.get_logger().info(f'I heard: "{words}"')

        self.send_request(f'I heard: "{words}"')

    def send_request(self, text):

        request = Speak.Request()
        request.words = text

        # Send the request without blocking the node.
        future = self.cli.call_async(request)

        # Process the response when it becomes available.
        future.add_done_callback(self.response_callback)

    def response_callback(self, future):

        try:
            response = future.result()

            self.get_logger().info(
                f'Service response: {response.response}'
            )

        except Exception as exc:
            self.get_logger().error(
                f'Service request failed: {exc}'
            )


def main(args=None):

    rclpy.init(args=args)
    speak_client = SpeakClient()

    try:
        rclpy.spin(speak_client)

    except KeyboardInterrupt:
        pass

    finally:
        speak_client.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
