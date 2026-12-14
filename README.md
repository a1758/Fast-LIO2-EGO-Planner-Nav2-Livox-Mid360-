# Fast-LIO2 + EGO-Planner + Nav2（Livox Mid360）仿真集成

基于 **ROS 2 Humble + Gazebo** 的多模块仿真集成仓库：用 **FAST-LIO2** 做激光惯性里程计与建图，用 **FAST-LIO-LOCALIZATION** 在已有 PCD 地图上做重定位，用 **Nav2** 做全局路径规划，**EGO-Planner** 做局部三维轨迹规划与避障。

主要跑通的两条链路：

- **链路 A（移动机器人 / 室内场景）**：`wpr_simulation2` 家庭场景 + Mid360 仿真 → FAST-LIO2 建图 → 保存 PCD → 加载 PCD 重定位 → Nav2 全局规划。
- **链路 B（无人机）**：EGO-Planner 自带随机地图 + SO3 动力学仿真，验证局部轨迹规划与避障。

---

## 1. 仓库结构

```
.
├── ros2_ws/
│   └── src/                      # 全部源码（7 个 ROS 2 包）
├── maps/
│   └── maps/
│       ├── room_map.pcd          # 室内场景建图结果（重定位用）
│       └── mid360_mapping.yaml    # 建图用 FAST-LIO 参数（开 pcd_save_en）
├── LICENSE                       # MIT
└── README.md
```

各包作用：

| 目录（`ros2_ws/src/` 下） | 包名 | 作用 |
| --- | --- | --- |
| `FAST_LIO_ROS2` | `fast_lio` | FAST-LIO2 激光惯性里程计 / 建图 |
| `FAST_LIO_LOCALIZATION2` | `fast_lio_localization` | 在已有 PCD 地图上做全局重定位 + 位姿融合 |
| `ego-planner-swarm` | `ego_planner` 等 | EGO-Planner 局部轨迹规划、多机协同、无人机仿真 |
| `nav2_3d_config` | `nav2_3d_config` | Nav2 全局规划参数、RViz 配置、2D 栅格地图 |
| `livox_ros_driver2` | `livox_ros_driver2` | Livox 雷达 ROS 2 驱动（真实设备 / 备用） |
| `livox_laser_simulation_ros2` | `ros2_livox_simulation` | Gazebo 中的 Livox（含 Mid360）仿真插件 |
| `wpr_simulation2` | `wpr_simulation2` | WPB 家庭机器人场景（含 `wpb_home_mid360.xacro`） |

---

## 2. 环境要求

- **Ubuntu 22.04** + **ROS 2 Humble**（推荐；Foxy 需自行调整依赖版本）
- Gazebo 11 Classic（`ros-humble-gazebo-ros-pkgs`）
- PCL、Eigen3、OpenCV、Boost（`rosdep` 可全部解决）
- **Livox-SDK2**（编译 `livox_ros_driver2` 必需）
- 硬件：建议 ≥8 核 CPU、≥16 GB 内存、支持 OpenGL 3.3 的独显；磁盘预留 ≥20 GB

> 仓库不含 `build/ install/ log/` 等编译产物，首次使用需在本机重新编译。

---

## 3. 安装依赖

```bash
sudo apt update
sudo apt install -y ros-humble-pcl-ros ros-humble-gazebo-ros-pkgs \
                    ros-humble-navigation2 ros-humble-nav2-bringup \
                    ros-humble-tf2-ros ros-humble-xacro

# Livox-SDK2
git clone https://github.com/Livox-SDK/Livox-SDK2.git
cd Livox-SDK2 && mkdir build && cd build
cmake .. && make -j4 && sudo make install
sudo ldconfig
cd -

# 其余依赖
cd ros2_ws
rosdep install --from-paths src --ignore-src -r -y
```

---

## 4. 补全 ikd-Tree 子模块（**必做，否则编译失败**）

`FAST_LIO_LOCALIZATION2/include/ikd-Tree` 在原仓库中是 git submodule，本仓库出于体积限制保留了空目录。二选一：

```bash
# 方式一：拉取子模块
cd ros2_ws/src/FAST_LIO_LOCALIZATION2
git submodule update --init --recursive

# 方式二：直接复用仓库内已有的副本
cp -r ros2_ws/src/FAST_LIO_ROS2/include/ikd-Tree \
      ros2_ws/src/FAST_LIO_LOCALIZATION2/include/
```

---

## 5. 编译

```bash
cd ros2_ws
colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release
source install/setup.bash
```

内存不足（编译被 OOM kill）时加 `--parallel-workers 2`。

如果 `fast_lio` 启动报 **找不到 `livox_sdk_shared.so`**：

```bash
export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH
```

建议写入 `~/.bashrc`：

```bash
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc          # 换成你的实际路径
echo "export LD_LIBRARY_PATH=/usr/local/lib:\$LD_LIBRARY_PATH" >> ~/.bashrc
```

---

## 6. 开跑前必须改的两处硬编码路径

原作者的机器路径被写死，换机器后不改会直接报错：

**① `ros2_ws/src/FAST_LIO_LOCALIZATION2/launch/livox.launch.py`**（仅用真实雷达时需要）

```python
package_path = "/home/wheelchair2/livox_ws/src/livox_ros_driver2"   # 改成本机路径
```

用仿真跑重定位时可以不启这个 launch，忽略即可。

**② `ros2_ws/src/nav2_3d_config/launch/nav_3d.launch.py`**（要去掉绝对路径）

```python
# 原本：'/home/yuyue/ros2_ws/src/nav2_3d_config/maps/map.yaml'
#       '/home/yuyue/ros2_ws/src/nav2_3d_config/params/nav2_params_2d.yaml'
from ament_index_python.packages import get_package_share_directory
import os
pkg_dir = get_package_share_directory('nav2_3d_config')
map_yaml   = os.path.join(pkg_dir, 'maps', 'map.yaml')
params_yaml = os.path.join(pkg_dir, 'params', 'nav2_params_2d.yaml')
```

再把这两个变量替换掉 `map_server` 的 `yaml_filename` 与 `planner_server` 的 `parameters`。

---

## 7. 链路 A：室内场景 → 建图 / 重定位 / 全局规划

### 7.1 启动仿真世界（终端 1）

```bash
ros2 launch wpr_simulation2 robocup_home_mid360.launch.py
```

会启动 `robocup_home.world` + `wpb_home` 底盘 + Mid360 雷达（话题 `/mid360`）+ IMU（`/imu/data`）+ Kinect 相机，机器人在场景中的初始位姿为 `(-6.0, -0.5, 0)`。

### 7.2 FAST-LIO2 建图（终端 2）

```bash
ros2 launch fast_lio mapping.launch.py use_sim_time:=true
```

默认读取 `fast_lio/config/mid360.yaml`，关键参数：

| 参数 | 值 | 说明 |
| --- | --- | --- |
| `lid_topic` | `/mid360` | 与仿真插件发布的话题一致 |
| `imu_topic` | `/imu/data` | 与 `wpb_home_mid360.xacro` 里的 IMU 重映射一致 |
| `lidar_type` | `1` | Livox 系列 |
| `det_range` | `25.0` | 探测距离（m） |
| `filter_size_surf` / `filter_size_map` | `0.25` | 体素滤波尺寸 |
| `extrinsic_T` / `extrinsic_R` | 见文件 | 雷达-IMU 外参（在线估计已开启） |

RViz 里看 `/cloud_registered`（当前帧配准点云）与 `/Odometry`（位姿）。控制机器人走完场景后 `Ctrl+C`，地图保存在：

```bash
ros2_ws/src/FAST_LIO_ROS2/PCD/scans.pcd    # pcd_save_en 为 true 时生成
```

本仓库 `maps/maps/room_map.pcd` 即该场景的建图结果，可直接跳到 7.3。

### 7.3 重定位（终端 3）

**先改话题**：`FAST_LIO_LOCALIZATION2/config/mid360.yaml` 默认订阅真实雷达的 `/livox/lidar`、`/livox/imu`，仿真里要改掉：

```yaml
lid_topic:  "/mid360"
imu_topic:  "/imu/data"
```

然后启动（地图路径用绝对路径）：

```bash
ros2 launch fast_lio_localization localization.launch.py \
  map:=$HOME/ros2_ws/src/../../maps/maps/room_map.pcd \
  use_sim_time:=true
```

该 launch 会同时起 `fastlio_mapping`、`global_localization.py`（PCD 全局匹配）、`transform_fusion.py`（输出地图坐标系下的融合位姿）以及 `pcl_ros` 的 `pcd_to_pointcloud`（把 PCD 发布到 `/map`）。重定位收敛后，`map → camera_init` 的偏差会被修正，机器人在 `map` 坐标系下的位姿可直接给 Nav2 用。

### 7.4 Nav2 全局规划（终端 4）

改完第 6 节的硬编码后：

```bash
ros2 launch nav2_3d_config nav_3d.launch.py
```

用的是 `nav2_navfn_planner/NavfnPlanner` + 静态地图 `maps/map.yaml`（`map.pgm`，分辨率 0.05 m，原点 `[-6, -4.03]`），RViz 里用 **2D Goal Pose** 下发目标点即可看到全局路径。

---

## 8. 链路 B：EGO-Planner 无人机避障仿真

```bash
ros2 launch ego_planner single_run_in_sim.launch.py
```

会启动 `map_generator` 随机森林地图（26×20×3 m、250 个障碍物）、`so3_quadrotor_simulator` 动力学、`traj_server` 与 EGO-Planner 规划节点。常用参数：

```bash
ros2 launch ego_planner single_run_in_sim.launch.py \
  map_size_x:=50.0 map_size_y:=25.0 map_size_z:=2.0 \
  use_dynamic:=true obj_num:=20 odom_topic:=visual_slam/odom
```

可视化与多机：

```bash
ros2 launch ego_planner rviz.launch.py           # 轨迹 / 局部地图可视化
ros2 launch ego_planner swarm.launch.py          # 多机协同
ros2 launch ego_planner swarm_large.launch.py    # 大规模多机
```

---

## 9. 话题与坐标系速查

| 名称 | 说明 |
| --- | --- |
| `/mid360` | Mid360 仿真点云（FAST-LIO 的 `lid_topic`） |
| `/imu/data` | 仿真 IMU（FAST-LIO 的 `imu_topic`） |
| `/Odometry` | FAST-LIO2 输出的激光惯性里程计 |
| `/cloud_registered` | 当前帧配准后的点云（世界系） |
| `/cloud_registered_body` | 当前帧点云（机体系） |
| `/Laser_map` | 增量式全局点云地图 |
| `/path` | FAST-LIO2 输出的轨迹 |
| `/map` | 重定位时由 PCD 发布的地图点云 |
| `camera_init` / `body` | FAST-LIO 的世界系 / 机体系（`map → camera_init` 由 `transform_fusion` 修正） |

---

## 10. 常见问题

| 现象 | 处理 |
| --- | --- |
| `liblivox_sdk_shared.so: cannot open shared object file` | 装完 Livox-SDK2 后执行 `sudo ldconfig`，并设置 `LD_LIBRARY_PATH=/usr/local/lib` |
| Gazebo 黑屏 / 卡死 | 更新显卡驱动；临时用软件渲染 `LIBGL_ALWAYS_SOFTWARE=1 gazebo` |
| 重定位一直不收敛 | 检查 7.3 的话题是否改成 `/mid360`、`/imu/data`；确认 PCD 与当前场景一致；适当调 `localization_threshold`、`map_voxel_size` |
| Nav2 报 `map.yaml` 找不到 | 第 6 节的绝对路径没改 |
| `fast_lio_localization` 编译报 ikd-Tree 缺失 | 第 4 节没做 |
| 点云太密、CPU 占用高 | 调大 `point_filter_num`、`filter_size_surf`，或降低仿真点云密度 |
| `use_sim_time` 不一致导致 TF 报错 | 所有节点统一加 `use_sim_time:=true`（或全部不加） |
| `colcon build` 中途被 kill | 内存不足，`--parallel-workers 2` 重试 |

---

## 11. Release 附件

仓库本体只放源码（克隆轻量、可复现）。演示视频与完整原始工作区打包放在 **Releases** 页面：

- `relocalization-demo.mp4`（源文件名 `重定位效果.mp4`）：重定位效果演示
- `projects-source.tar.gz`：原始 `ros2_ws` 完整打包（含编译产物，约 233 MB）

---

## 12. 参考与致谢

- [FAST-LIO2](https://github.com/hku-mars/FAST_LIO) — HKU MARS Lab
- [FAST-LIO-LOCALIZATION](https://github.com/HViktorTsoi/FAST_LIO_LOCALIZATION) — 重定位部分
- [EGO-Planner](https://github.com/ZJU-FAST-Lab/ego-planner-swarm) — ZJU FAST Lab
- [Nav2](https://github.com/ros-navigation/navigation2)、[livox_ros_driver2](https://github.com/Livox-SDK/livox_ros_driver2)、livox_laser_simulation_ros2、wpr_simulation

## 13. License

本仓库代码以 **MIT** 许可发布，见 [LICENSE](LICENSE)。上述第三方组件仍遵循各自的原始许可。
