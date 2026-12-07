
import io
from gtts import gTTS
from pydub import AudioSegment
from pydub.playback import play
from aisd_msgs.srv import Speak

import rclpy
from rclpy.node import Node


class SpeakService(Node):

    def __init__(self):
        super().__init__('speak')

        # Create the ROS 2 speaking service.
        self.srv = self.create_service(
            Speak, 'speak', self.speak_callback
        )

        self.get_logger().info('Speaking service ready')

    def speak_callback(self, request, response):

        self.get_logger().info(
            f'Speaking: {request.words}'
        )

        # Create a temporary audio buffer in memory.
        with io.BytesIO() as f:

            # Convert the requested text into English speech.
            gTTS(
                text=request.words,
                lang='en'
            ).write_to_fp(f)

            # Move to the beginning of the audio buffer.
            f.seek(0)

            # Decode the generated MP3 audio.
            song = AudioSegment.from_file(
                f, format="mp3"
            )

            # Play the audio through the speakers.
            play(song)

            # Confirm successful playback to the client.
            response.response = "OK"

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
