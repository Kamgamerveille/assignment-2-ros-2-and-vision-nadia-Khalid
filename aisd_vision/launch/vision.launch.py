
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():

    return LaunchDescription([

        # Start the camera image publisher
        Node(
            package='aisd_vision',
            executable='image_publisher',
            name='image_publisher',
            output='screen'
        ),

        # Start hand gesture recognition
        Node(
            package='aisd_vision',
            executable='hands',
            name='hands',
            output='screen'
        )

    ])
