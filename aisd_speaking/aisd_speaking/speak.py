#!/usr/bin/env python3

import io
import time
import subprocess

from gtts import gTTS
from pydub import AudioSegment
from aisd_msgs.srv import Speak
from std_msgs.msg import Bool

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy

class SpeakService(Node):

    def __init__(self):
        super().__init__('speak')

        qos = QoSProfile(
            depth=1,
            durability=DurabilityPolicy.TRANSIENT_LOCAL
        )

        self.status_pub = self.create_publisher(
            Bool, 'is_speaking', qos
        )

        self.srv = self.create_service(
            Speak, 'speak', self.speak_callback
        )

        self.publish_status(False)

        self.get_logger().info('Speaking service ready')

    def publish_status(self, status):
        msg = Bool()
        msg.data = status
        self.status_pub.publish(msg)

    def speak_callback(self, request, response):

        self.publish_status(True)

        self.get_logger().info(
            'Microphone pause requested'
        )

        try:
            self.get_logger().info(
                f'Speaking: {request.words}'
            )

            with io.BytesIO() as f:

                gTTS(
                    text=request.words,
                    lang='en'
                ).write_to_fp(f)

                f.seek(0)

                song = AudioSegment.from_file(
                    f, format='mp3'
                )

                with io.BytesIO() as wav_buffer:

                    song.export(
                        wav_buffer, format='wav'
                    )

                    subprocess.run(
                        ['aplay', '-D', 'plughw:0,0'],
                        input=wav_buffer.getvalue(),
                        check=True
                    )

            response.response = 'OK'

        except Exception as exc:

            self.get_logger().error(str(exc))
            response.response = 'ERROR'

        finally:

            # Allow residual speaker audio to disappear.
            time.sleep(0.8)

            self.publish_status(False)

            self.get_logger().info(
                'Microphone resume requested'
            )

        return response

def main(args=None):

    rclpy.init(args=args)
    node = SpeakService()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
