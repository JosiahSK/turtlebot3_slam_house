FROM osrf/ros:humble-desktop

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    ros-humble-gazebo-ros-pkgs \
    ros-humble-turtlebot3-gazebo \
    ros-humble-slam-toolbox \
    ros-humble-navigation2 \
    ros-humble-nav2-bringup \
    python3-tk \
    python3-colcon-common-extensions \
    && rm -rf /var/lib/apt/lists/*

ENV TURTLEBOT3_MODEL=burger

# Preload Gazebo models referenced by turtlebot3_house.world so Gazebo does not
# stall trying to download them from http://models.gazebosim.org/ on first run.
RUN git clone --depth 1 --filter=blob:none --sparse https://github.com/osrf/gazebo_models.git /tmp/gazebo_models && \
    cd /tmp/gazebo_models && \
    git sparse-checkout set cafe_table first_2015_trash_can mailbox table_marble && \
    cp -r cafe_table first_2015_trash_can mailbox table_marble /usr/share/gazebo-11/models/ && \
    rm -rf /tmp/gazebo_models

RUN mkdir -p /ws/src && \
    printf '\nsource /opt/ros/humble/setup.bash\n\
[ -f /usr/share/gazebo/setup.sh ] && source /usr/share/gazebo/setup.sh\n\
export TURTLEBOT3_MODEL=burger\n\
[ -f /ws/install/setup.bash ] && source /ws/install/setup.bash\n' >> /root/.bashrc

WORKDIR /ws
