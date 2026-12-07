
import os

from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    config = os.path.join(
        get_package_share_directory('aisd_motion'),
        'config',
        'turtlesim.yaml'
    )

    return LaunchDescription([

        # Start the Turtlesim simulator
        Node(
            package='turtlesim',
            executable='turtlesim_node',
            name='turtlesim',
            output='screen'
        ),

        # Start the hand gesture motion controller
        Node(
            package='aisd_motion',
            executable='move',
            name='move',
            parameters=[config],
            output='screen'
        )

    ])
