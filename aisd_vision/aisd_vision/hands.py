import math
import rclpy
import cv2
import mediapipe as mp
import numpy as np

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from aisd_msgs.msg import Hand


class Hands(Node):

    def __init__(self):
        super().__init__('hands')

        self.br = CvBridge()

        self.declare_parameter('tilt_threshold', 45.0)
        self.declare_parameter('upright_threshold', 20.0)
        self.declare_parameter('confirmation_frames', 3)
        self.declare_parameter('mirror_image', True)

        self.tilt_threshold = self.get_parameter(
            'tilt_threshold').value

        self.upright_threshold = self.get_parameter(
            'upright_threshold').value

        self.confirmation_frames = self.get_parameter(
            'confirmation_frames').value

        self.mirror_image = self.get_parameter(
            'mirror_image').value

        self.subscription = self.create_subscription(
            Image,
            'video_frames',
            self.listener_callback,
            qos_profile_sensor_data
        )

        self.hand_publisher = self.create_publisher(
            Hand, 'cmd_hand', 10
        )

        self.detector = mp.solutions.hands.Hands(
            max_num_hands=2,
            model_complexity=0,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        )

        self.previous_gesture = Hand.STOP
        self.gesture_count = 0
        self.last_command = Hand.STOP

        self.get_logger().info(
            'Full-hand gesture recognition ready'
        )

    def joint_angle(self, a, b, c):

        v1 = a - b
        v2 = c - b

        denominator = (
            np.linalg.norm(v1) * np.linalg.norm(v2)
        )

        if denominator < 1e-8:
            return 0.0

        cosine = np.dot(v1, v2) / denominator

        return math.degrees(
            math.acos(np.clip(cosine, -1.0, 1.0))
        )

    def count_extended_fingers(self, points):

        fingers = [
            (5, 6, 8),
            (9, 10, 12),
            (13, 14, 16),
            (17, 18, 20)
        ]

        count = 0

        for mcp, pip, tip in fingers:

            angle = self.joint_angle(
                points[mcp],
                points[pip],
                points[tip]
            )

            if angle > 150.0:
                count += 1

        return count

    def classify_gesture(self, landmarks, handedness,
                         width, height):

        points = np.array([
            [lm.x * width,
             lm.y * height,
             lm.z * width]
            for lm in landmarks
        ])

        if not np.isfinite(points).all():
            return Hand.STOP, 0.0

        # Determine whether the hand is open
        extended = self.count_extended_fingers(points)

        # Closed or partially closed hand: STOP
        if extended < 4:
            return Hand.STOP, 0.0

        # Wrist-to-middle-finger orientation
        direction = points[9] - points[0]

        tilt = math.degrees(
            math.atan2(direction[0], -direction[1])
        )

        # Estimate palm orientation using palm landmarks
        index_vector = points[5] - points[0]
        pinky_vector = points[17] - points[0]

        normal = np.cross(index_vector, pinky_vector)
        magnitude = np.linalg.norm(normal)

        if magnitude < 1e-8:
            return Hand.STOP, tilt

        normal = normal / magnitude

        # Reject ambiguous side-facing hands
        if abs(normal[2]) < 0.45:
            return Hand.STOP, tilt

        # MediaPipe handedness assumes mirrored input
        if handedness == 'Right':
            palm_facing = normal[2] > 0
        else:
            palm_facing = normal[2] < 0

        # Reject upside-down or excessive tilts
        if abs(tilt) > 100.0:
            return Hand.STOP, tilt

        # Back of hand facing camera
        if not palm_facing:

            if abs(tilt) <= self.upright_threshold:
                return Hand.FORWARD, tilt

            if tilt <= -self.tilt_threshold:
                return Hand.LEFT, tilt

        # Palm facing camera
        else:

            if abs(tilt) <= self.upright_threshold:
                return Hand.BACKWARD, tilt

            if tilt >= self.tilt_threshold:
                return Hand.RIGHT, tilt

        # Unrecognized gesture
        return Hand.STOP, tilt

    def listener_callback(self, msg):

        hand_msg = Hand()

        hand_msg.gesture = Hand.STOP
        hand_msg.hand_detected = False
        hand_msg.tilt_angle = 0.0
        hand_msg.xpinky = 0.0
        hand_msg.xindex = 0.5

        gesture = Hand.STOP

        try:

            image = self.br.imgmsg_to_cv2(
                msg, desired_encoding='bgr8'
            )

            if self.mirror_image:
                image = cv2.flip(image, 1)

            height, width = image.shape[:2]

            rgb = cv2.cvtColor(
                image, cv2.COLOR_BGR2RGB
            )

            results = self.detector.process(rgb)

            # Allow exactly one hand for safe control
            if (
                results.multi_hand_landmarks
                and results.multi_handedness
                and len(results.multi_hand_landmarks) == 1
            ):

                landmarks = (
                    results.multi_hand_landmarks[0].landmark
                )

                classification = (
                    results.multi_handedness[0]
                    .classification[0]
                )

                handedness = classification.label

                if not self.mirror_image:
                    handedness = (
                        'Left' if handedness == 'Right'
                        else 'Right'
                    )

                hand_msg.hand_detected = True
                hand_msg.xindex = landmarks[8].x

                if classification.score >= 0.8:

                    gesture, tilt = self.classify_gesture(
                        landmarks,
                        handedness,
                        width,
                        height
                    )

                    hand_msg.tilt_angle = tilt

        except Exception as error:

            self.get_logger().error(
                f'Hand detection error: {error}'
            )

            gesture = Hand.STOP

        # STOP commands are immediate
        if gesture == Hand.STOP:

            self.gesture_count = 0
            self.previous_gesture = Hand.STOP

        else:

            if gesture == self.previous_gesture:
                self.gesture_count += 1

            else:
                self.previous_gesture = gesture
                self.gesture_count = 1

            # Require consistent detection before moving
            if self.gesture_count >= self.confirmation_frames:
                hand_msg.gesture = gesture

        # Log only when the command changes
        if hand_msg.gesture != self.last_command:

            names = {
                Hand.STOP: 'STOP',
                Hand.FORWARD: 'FORWARD',
                Hand.BACKWARD: 'BACKWARD',
                Hand.LEFT: 'LEFT',
                Hand.RIGHT: 'RIGHT'
            }

            self.get_logger().info(
                f'Gesture: {names[hand_msg.gesture]} '
                f'| Tilt: {hand_msg.tilt_angle:.1f}'
            )

            self.last_command = hand_msg.gesture

        self.hand_publisher.publish(hand_msg)

    def destroy_node(self):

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
