
import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'aisd_motion'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),

    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),

        ('share/' + package_name,
            ['package.xml']),

        # Install YAML configuration files
        (os.path.join('share', package_name, 'config'),
            glob('config/*.yaml')),

        # Install ROS 2 launch files
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),
    ],

    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='nadia',
    maintainer_email='nadia@todo.todo',
    description='Hand gesture motion control for Turtlesim and Create 3',
    license='TODO: License declaration',

    extras_require={
        'test': [
            'pytest',
        ],
    },

    entry_points={
        'console_scripts': [
            'move = aisd_motion.move:main',
        ],
    },
)
