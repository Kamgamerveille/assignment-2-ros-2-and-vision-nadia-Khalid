
import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    config = os.path.join(
        get_package_share_directory('aisd_motion'),
        'config',
        'create3.yaml'
    )

    return LaunchDescription([

        # Allow the robot velocity topic to be configured
        DeclareLaunchArgument(
            'velocity_topic',
            default_value='/cmd_vel',
            description='Create 3 velocity command topic'
        ),

        # Start the physical robot motion controller
        Node(
            package='aisd_motion',
            executable='move',
            name='move',
            parameters=[
                config,
                {
                    'velocity_topic':
                        LaunchConfiguration('velocity_topic')
                }
            ],
            output='screen'
        )

    ])
