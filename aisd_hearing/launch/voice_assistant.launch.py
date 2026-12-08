from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition
from launch.substitutions import PythonExpression
from launch_ros.actions import Node


def generate_launch_description():

    mode = LaunchConfiguration('mode')

    return LaunchDescription([

        # Select the operating mode.
        DeclareLaunchArgument(
            'mode',
            default_value='llm',
            choices=['echo', 'llm'],
            description='Choose echo or AI assistant mode'
        ),

        # Text-to-speech service (both modes).
        Node(
            package='aisd_speaking',
            executable='speak',
            name='speak',
            output='screen'
        ),

        # Original echo functionality.
        Node(
            package='aisd_hearing',
            executable='speak_client',
            name='speak_client',
            condition=IfCondition(
                PythonExpression(["'", mode, "' == 'echo'"])
            ),
            output='screen'
        ),

        # Ollama intelligent response generation.
        Node(
            package='aisd_hearing',
            executable='llm_client',
            name='llm_client',
            condition=IfCondition(
                PythonExpression(["'", mode, "' == 'llm'"])
            ),
            output='screen'
        ),

        # Whisper speech recognition (both modes).
        Node(
            package='aisd_hearing',
            executable='words_publisher',
            name='words_publisher',
            output='screen'
        ),

        # Microphone recording (both modes).
        Node(
            package='aisd_hearing',
            executable='recording_publisher',
            name='recording_publisher',
            arguments=['1'],
            output='screen'
        ),

    ])
