FROM docker.io/library/ros:jazzy-ros-base

# Nur rqt (Bedienoberfläche, siehe README) + colcon dazu, bewusst kein
# ros-jazzy-desktop (kein RViz/Gazebo/Demos, die wir nicht brauchen)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-rqt \
    ros-jazzy-rqt-common-plugins \
    python3-colcon-common-extensions \
    python3-psycopg2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

CMD ["sleep", "infinity"]
