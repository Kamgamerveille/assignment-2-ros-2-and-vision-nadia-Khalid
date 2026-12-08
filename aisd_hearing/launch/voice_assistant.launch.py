
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():

    return LaunchDescription([

        # Text-to-speech service
        Node(
            package='aisd_speaking',
            executable='speak',
            name='speak',
            output='screen'
        ),

        # Ollama intelligent response generation
        Node(
            package='aisd_hearing',
            executable='llm_client',
            name='llm_client',
            output='screen'
        ),

        # Whisper speech recognition
        Node(
            package='aisd_hearing',
            executable='words_publisher',
            name='words_publisher',
            output='screen'
        ),

        # Microphone recording
        Node(
            package='aisd_hearing',
            executable='recording_publisher',
            name='recording_publisher',
            arguments=['1'],
            output='screen'
        ),

    ])
