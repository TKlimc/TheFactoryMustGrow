"""Startet die Simulations-Nodes von Meilenstein 1 zusammen: Action-Server (Prozessdauer/
Verzögerung/Fehler) und Preis-Service. Bündelt nur Start-Parameter -- die eigentliche
Simulationslogik liegt in factory_sim/simulation_core.py (siehe Simulation/README.md).
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time')
    time_acceleration = LaunchConfiguration('time_acceleration')

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Zeit von /clock statt der echten Uhr lesen (publiziert von sim_clock_publisher)',
        ),
        DeclareLaunchArgument(
            'time_acceleration',
            default_value='60.0',
            description='Wie viele simulierte Sekunden pro Realsekunde vergehen (sim_clock_publisher)',
        ),
        Node(
            package='factory_sim',
            executable='sim_clock_publisher',
            name='sim_clock_publisher',
            parameters=[{'time_acceleration': time_acceleration}],
        ),
        Node(
            package='factory_sim',
            executable='process_execution_server',
            name='process_execution_server',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
        Node(
            package='factory_sim',
            executable='price_service',
            name='price_service',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
    ])
