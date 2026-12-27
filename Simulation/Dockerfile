FROM docker.io/library/ros:jazzy-ros-base

# Nur rqt (Bedienoberfläche, siehe README) + colcon dazu, bewusst kein
# ros-jazzy-desktop (kein RViz/Gazebo/Demos, die wir nicht brauchen)
# python3-tk fürs eigenständige Trading-GUI-Fenster (factory_sql_logger/trading_gui.py)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-rqt \
    ros-jazzy-rqt-common-plugins \
    python3-colcon-common-extensions \
    python3-psycopg2 \
    python3-tk \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

CMD ["sleep", "infinity"]
