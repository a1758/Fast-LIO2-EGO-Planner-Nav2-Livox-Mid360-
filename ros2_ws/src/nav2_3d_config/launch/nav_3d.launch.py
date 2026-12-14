from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    # 获取RViz配置文件路径
    pkg_dir = get_package_share_directory('nav2_3d_config')
    rviz_config = os.path.join(pkg_dir, 'rviz', 'nav2_config.rviz')
    
    return LaunchDescription([
        # 0. TF: map -> camera_init (静态TF，表示地图原点与SLAM起始点重合)
        # 如果使用SLAM定位，这个TF可能由SLAM系统发布
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0', '0', '0', '0', '0', '0', 'map', 'camera_init'],
            name='static_map_to_camera_init_publisher'
        ),
        
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0', '0', '0', '0', '0', '0', 'camera_init', 'odom'],
            name='static_camera_init_to_baselink_publisher'
        ),
        
        # 2. Map Server
        Node(
            package='nav2_map_server',
            executable='map_server',
            name='map_server',
            output='screen',
            parameters=[{'yaml_filename': '/home/yuyue/ros2_ws/src/nav2_3d_config/maps/map.yaml'}]
        ),
            
        # 3. Planner Server (提供全局规划服务)
        Node(
            package='nav2_planner',
            executable='planner_server',
            name='planner_server',
            output='screen',
            parameters=['/home/yuyue/ros2_ws/src/nav2_3d_config/params/nav2_params_2d.yaml']
        ),

        # 4. Lifecycle Manager (管理上述节点的生命周期)
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_navigation',
            output='screen',
            parameters=[{'use_sim_time': True},
                        {'autostart': True},
                        {'node_names': ['map_server', 'planner_server']}]),
        
        # 5. RViz2 (可选，用于可视化)
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': True}]
        )
    ])