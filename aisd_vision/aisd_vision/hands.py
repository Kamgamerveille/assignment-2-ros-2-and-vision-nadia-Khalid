
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import mediapipe as mp

from aisd_msgs.msg import Hand

mp_hands = mp.solutions.hands


class Hands(Node):

    def __init__(self):
        super().__init__('hands')

        # Convert ROS 2 images into OpenCV images
        self.br = CvBridge()

        # Subscribe to camera images
        self.subscription = self.create_subscription(
            Image,
            'video_frames',
            self.listener_callback,
            10
        )

        # Publish hand coordinates
        self.hand_publisher = self.create_publisher(
            Hand,
            'cmd_hand',
            10
        )

        # Initialize MediaPipe hand detection
        self.detector = mp_hands.Hands(
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        self.get_logger().info(
            'Hand gesture recognition ready'
        )

    def listener_callback(self, msg):

        # Default message: stop the robot
        hand_msg = Hand()
        hand_msg.xindex = 0.5
        hand_msg.xpinky = 0.0

        try:

            # Convert ROS image into OpenCV format
            image = self.br.imgmsg_to_cv2(
                msg,
                desired_encoding='bgr8'
            )

            # Convert BGR to RGB for MediaPipe
            image = cv2.cvtColor(
                image,
                cv2.COLOR_BGR2RGB
            )

            # Detect hand landmarks
            results = self.detector.process(image)

            if results.multi_hand_landmarks:

                landmarks = (
                    results.multi_hand_landmarks[0].landmark
                )

                # Index finger landmark identifiers
                INDEX_FINGER_TIP = 8
                INDEX_FINGER_PIP = 6

                # Horizontal index finger position
                hand_msg.xindex = landmarks[
                    INDEX_FINGER_TIP
                ].x

                # Enable movement only when index is raised
                hand_msg.xpinky = (
                    1.0
                    if landmarks[INDEX_FINGER_TIP].y
                    < landmarks[INDEX_FINGER_PIP].y
                    else 0.0
                )

        except Exception as error:

            self.get_logger().error(
                f'Hand detection error: {error}'
            )

            # Stop if image processing fails
            hand_msg.xindex = 0.5
            hand_msg.xpinky = 0.0

        # Always publish, including when no hand is detected
        self.hand_publisher.publish(hand_msg)

    def destroy_node(self):

        # Release MediaPipe resources
        self.detector.close()

        return super().destroy_node()


def main(args=None):

    rclpy.init(args=args)

    hands = Hands()

    try:
        rclpy.spin(hands)

    except KeyboardInterrupt:
        pass

    finally:

        hands.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
