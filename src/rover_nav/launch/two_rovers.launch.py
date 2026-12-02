import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    rover_launch = os.path.join(
        get_package_share_directory('rover_nav'), 'launch', 'rover.launch.py')

    return LaunchDescription([
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(rover_launch),
            launch_arguments={'namespace': 'r1', 'rover_id': '523'}.items()),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(rover_launch),
            launch_arguments={'namespace': 'r2', 'rover_id': '524'}.items()),
    ])