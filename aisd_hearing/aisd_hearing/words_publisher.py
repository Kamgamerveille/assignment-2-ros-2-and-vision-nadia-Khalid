#!/usr/bin/env python3

import re
import whisper
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class WordsPublisher(Node):

    def __init__(self):
        super().__init__('words_publisher')

        self.publisher_ = self.create_publisher(
            String, 'words', 10
        )

        # Load the faster English Whisper model.
        self.model = whisper.load_model(
            'tiny.en', device='cpu'
        )

        # Keep only the latest pending recording.
        self.subscription = self.create_subscription(
            String,
            'recording',
            self.listener_callback,
            1
        )

        self.get_logger().info('Whisper model ready')

    def listener_callback(self, msg):

        self.get_logger().info(
            f'Analysing: {msg.data}'
        )

        try:
            result = self.model.transcribe(
                msg.data,
                fp16=False,
                language='en',
                task='transcribe',
                condition_on_previous_text=False,
                temperature=0.0,
                no_speech_threshold=0.4,
                logprob_threshold=-0.8,
                compression_ratio_threshold=1.8
            )

            # Reject unreliable speech segments.
            segments = [
                s['text'].strip()
                for s in result.get('segments', [])
                if s.get('no_speech_prob', 1.0) < 0.4
                and s.get('avg_logprob', -10) > -0.8
                and s.get('compression_ratio', 10) < 1.8
            ]

            words = ' '.join(segments).strip()

            if not words:
                self.get_logger().info(
                    'No reliable speech detected'
                )
                return

            # Reject excessively repetitive text.
            tokens = re.findall(r'\b\w+\b', words.lower())

            if len(tokens) >= 8:
                ratio = len(set(tokens)) / len(tokens)

                if ratio < 0.35:
                    self.get_logger().warning(
                        'Repetitive transcription ignored'
                    )
                    return

            self.get_logger().info(
                f'I heard: {words}'
            )

            text = String()
            text.data = words
            self.publisher_.publish(text)

        except Exception as exc:
            self.get_logger().error(
                f'Transcription failed: {exc}'
            )


def main(args=None):
    rclpy.init(args=args)
    node = WordsPublisher()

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
