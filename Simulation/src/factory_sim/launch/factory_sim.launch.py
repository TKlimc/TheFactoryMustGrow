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

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Zeit von /clock statt der echten Uhr lesen (sobald ein Sim-Clock-Node läuft)',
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
