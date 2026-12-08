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

        DeclareLaunchArgument(
            'velocity_topic',
            default_value='/cmd_vel',
            description='Create 3 velocity topic'
        ),

        DeclareLaunchArgument(
            'odom_topic',
            default_value='/odom',
            description='Create 3 odometry topic'
        ),

        Node(
            package='aisd_motion',
            executable='move',
            name='move',

            parameters=[
                config,
                {
                    'odom_topic':
                    LaunchConfiguration('odom_topic')
                }
            ],

            remappings=[
                (
                    'cmd_vel',
                    LaunchConfiguration('velocity_topic')
                )
            ],

            output='screen'
        )

    ])
