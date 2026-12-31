import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_turtlebot3_gazebo = get_package_share_directory('turtlebot3_gazebo')
    pkg_slam_toolbox = get_package_share_directory('slam_toolbox')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')
    pkg_turtlebot3_slam_house = get_package_share_directory('turtlebot3_slam_house')

    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz = LaunchConfiguration('use_rviz')
    use_teleop = LaunchConfiguration('use_teleop')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock if true'
    )
    declare_use_rviz = DeclareLaunchArgument(
        'use_rviz',
        default_value='true',
        description='Launch RViz2 if true'
    )
    declare_use_teleop = DeclareLaunchArgument(
        'use_teleop',
        default_value='false',
        description='Launch Tkinter teleop GUI if true'
    )

    set_tb3_model = SetEnvironmentVariable('TURTLEBOT3_MODEL', 'burger')

    # 1. Classic Gazebo House World + TurtleBot3 Burger Spawner + Robot State Publisher
    turtlebot3_house_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_turtlebot3_gazebo, 'launch', 'turtlebot3_house.launch.py')
        ),
        launch_arguments={'use_sim_time': use_sim_time}.items()
    )

    # 2. SLAM Toolbox Online Async Mode
    slam_params_file = os.path.join(
        pkg_turtlebot3_slam_house, 'config', 'mapper_params_online_async.yaml'
    )
    slam_toolbox_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_slam_toolbox, 'launch', 'online_async_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'slam_params_file': slam_params_file
        }.items()
    )

    # 3. Nav2 Navigation Stack (without AMCL or map_server)
    nav2_params_file = os.path.join(
        pkg_turtlebot3_slam_house, 'config', 'nav2_params.yaml'
    )
    nav2_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2_bringup, 'launch', 'navigation_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': nav2_params_file,
            'use_composition': 'False',
            'autostart': 'true'
        }.items()
    )

    # 4. RViz2 with Nav2 default configuration
    rviz_config_file = os.path.join(pkg_nav2_bringup, 'rviz', 'nav2_default_view.rviz')
    rviz2_cmd = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz),
        output='screen'
    )

    # 5. Optional Teleop GUI Node
    teleop_gui_cmd = Node(
        package='turtlebot3_slam_house',
        executable='teleop_gui',
        name='teleop_gui',
        condition=IfCondition(use_teleop),
        output='screen'
    )

    ld = LaunchDescription()
    ld.add_action(declare_use_sim_time)
    ld.add_action(declare_use_rviz)
    ld.add_action(declare_use_teleop)
    ld.add_action(set_tb3_model)
    ld.add_action(turtlebot3_house_cmd)
    ld.add_action(slam_toolbox_cmd)
    ld.add_action(nav2_cmd)
    ld.add_action(rviz2_cmd)
    ld.add_action(teleop_gui_cmd)

    return ld
