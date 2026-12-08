#!/usr/bin/env python3

import requests
import rclpy

from rclpy.node import Node
from std_msgs.msg import String
from aisd_msgs.srv import Speak


class LLMClient(Node):

    def __init__(self):
        super().__init__('llm_client')

        self.model = 'qwen2.5:0.5b'
        self.url = 'http://localhost:11434/api/generate'
        self.busy = False

        # Connect to the speaking service.
        self.cli = self.create_client(Speak, 'speak')

        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info(
                'Waiting for speaking service...'
            )

        # Subscribe to recognized speech.
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            1
        )

        self.get_logger().info('LLM Client ready')

    def listener_callback(self, msg):

        text = msg.data.strip()

        if not text or self.busy:
            return

        self.busy = True

        self.get_logger().info(f'User: {text}')

        try:
            # Send recognized speech to Ollama.
            result = requests.post(
                self.url,
                json={
                    'model': self.model,
                    'prompt': (
                        'You are a helpful robot assistant. '
                        'Answer in English using one or two '
                        'short sentences.\n'
                        f'User: {text}\nAssistant:'
                    ),
                    'stream': False,
                    'keep_alive': 0,
                    'options': {
                        'num_ctx': 1024,
                        'num_predict': 60,
                        'temperature': 0.3
                    }
                },
                timeout=120
            )

            result.raise_for_status()

            answer = result.json()['response'].strip()

            if not answer:
                answer = 'Sorry, I could not generate an answer.'

        except Exception as e:
            self.get_logger().error(f'Ollama error: {e}')
            answer = 'Sorry, my AI model is unavailable.'

        self.get_logger().info(f'AI response: {answer}')

        # Send the generated answer to SpeakService.
        request = Speak.Request()
        request.words = answer

        future = self.cli.call_async(request)
        future.add_done_callback(self.response_callback)

    def response_callback(self, future):

        try:
            response = future.result()

            self.get_logger().info(
                f'Service response: {response.response}'
            )

        except Exception as e:
            self.get_logger().error(f'Speaking error: {e}')

        finally:
            self.busy = False


def main(args=None):

    rclpy.init(args=args)
    node = LLMClient()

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
