#!/usr/bin/env python3

import os
import sys
import wave
from array import array

import pyaudio
import rclpy

from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy
from std_msgs.msg import String, Bool
from ament_index_python.packages import get_package_share_directory

THRESHOLD = 2000
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16
RATE = 16000

SILENCE_CHUNKS = 15
MIN_CHUNKS = 5
MAX_CHUNKS = 156

class RecordingPublisher(Node):

    def __init__(self):
        super().__init__('recording_publisher')

        self.publisher_ = self.create_publisher(
            String, 'recording', 10
        )

        qos = QoSProfile(
            depth=1,
            durability=DurabilityPolicy.TRANSIENT_LOCAL
        )

        self.status_sub = self.create_subscription(
            Bool,
            'is_speaking',
            self.speaking_callback,
            qos
        )

        self.is_speaking = False
        self.frames = []
        self.speech_started = False
        self.silent_chunks = 0

        self.audio_path = os.path.join(
            get_package_share_directory('aisd_hearing'),
            'recordings'
        )

        os.makedirs(self.audio_path, exist_ok=True)

        self.p = pyaudio.PyAudio()

        args = rclpy.utilities.remove_ros_args(
            args=sys.argv
        )

        device = None

        if len(args) > 1:
            device = int(args[1])

        self.stream = self.p.open(
            format=FORMAT,
            channels=1,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE,
            input_device_index=device
        )

        self.timer = self.create_timer(
            0.02, self.listen
        )

        self.get_logger().info(
            f'RecordingPublisher ready. Device: {device}'
        )

    def reset_recording(self):
        self.frames = []
        self.speech_started = False
        self.silent_chunks = 0

    def speaking_callback(self, msg):

        self.is_speaking = msg.data

        # Discard recordings overlapping with playback.
        self.reset_recording()

        if self.is_speaking:

            self.get_logger().info(
                'Microphone paused'
            )

        else:

            self.get_logger().info(
                'Microphone resumed'
            )

    def listen(self):

        if self.stream.get_read_available() < CHUNK_SIZE:
            return

        data = self.stream.read(
            CHUNK_SIZE,
            exception_on_overflow=False
        )

        # Drain microphone input without recording it
        # while the system is speaking.
        if self.is_speaking:
            return

        samples = array('h', data)

        peak = max(
            (abs(i) for i in samples),
            default=0
        )

        silent = peak < THRESHOLD

        if not self.speech_started:

            if silent:
                return

            self.speech_started = True
            self.silent_chunks = 0

        self.frames.append(data)

        if silent:
            self.silent_chunks += 1
        else:
            self.silent_chunks = 0

        if (
            self.silent_chunks >= SILENCE_CHUNKS
            or len(self.frames) >= MAX_CHUNKS
        ):

            if len(self.frames) >= MIN_CHUNKS:
                self.publish_recording()

            self.reset_recording()

    def publish_recording(self):

        current_time = str(
            self.get_clock().now().nanoseconds
        )

        audio_file = os.path.join(
            self.audio_path,
            current_time + '.wav'
        )

        with wave.open(audio_file, 'wb') as wf:

            wf.setnchannels(1)
            wf.setsampwidth(
                self.p.get_sample_size(FORMAT)
            )
            wf.setframerate(RATE)
            wf.writeframes(b''.join(self.frames))

        msg = String()
        msg.data = audio_file

        self.publisher_.publish(msg)

        self.get_logger().info(
            f'Published recording: {audio_file}'
        )

    def close_audio(self):

        self.stream.stop_stream()
        self.stream.close()
        self.p.terminate()

def main(args=None):

    rclpy.init(args=args)
    node = RecordingPublisher()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close_audio()
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
