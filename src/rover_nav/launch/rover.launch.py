import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    namespace = LaunchConfiguration('namespace')
    params_file = LaunchConfiguration('params_file')
    rover_id = ParameterValue(LaunchConfiguration('rover_id'), value_type=int)

    default_params = os.path.join(
        get_package_share_directory('rover_nav'), 'config', 'rover_params.yaml')

    return LaunchDescription([
        DeclareLaunchArgument('namespace', default_value=''),
        DeclareLaunchArgument('params_file', default_value=default_params),
        DeclareLaunchArgument('rover_id', default_value='523'),

        Node(package='rover_power', executable='power_node', name='power_node',
             namespace=namespace, parameters=[params_file]),
        Node(package='rover_power', executable='health_node', name='health_node',
             namespace=namespace),
        Node(package='rover_power', executable='monitor_node', name='monitor_node',
             namespace=namespace, output='screen'),
        Node(package='rover_nav', executable='drive_node', name='drive_node',
             namespace=namespace, parameters=[params_file]),
        Node(package='rover_nav', executable='odom_node', name='odom_node',
             namespace=namespace, parameters=[params_file, {'rover_id': rover_id}]),
        Node(package='rover_nav', executable='navigator_node', name='navigator_node',
             namespace=namespace, output='screen'),
    ])