"""Publiziert /clock mit einstellbarem Tempo relativ zur Realzeit.

Andere Nodes laufen mit use_sim_time=true und beziehen ihre Zeit (Timer, sleep_for)
dadurch ausschließlich aus /clock statt von der echten Uhr -- siehe Kommentar in
process_execution_server.py und Simulation/README.md.
"""

import time

import rclpy
from rclpy.node import Node
from rosgraph_msgs.msg import Clock

DEFAULT_TIME_ACCELERATION = 60.0  # 1 simulierte Minute pro Realsekunde
PUBLISH_PERIOD_S = 0.05


class SimClockPublisher(Node):

    def __init__(self):
        super().__init__('sim_clock_publisher')

        self.declare_parameter('time_acceleration', DEFAULT_TIME_ACCELERATION)
        self._acceleration = self.get_parameter('time_acceleration').value

        self._publisher = self.create_publisher(Clock, '/clock', 10)
        self._sim_seconds = time.time()
        self._last_wall = time.monotonic()
        self._timer = self.create_timer(PUBLISH_PERIOD_S, self._tick)
        self.get_logger().info(f'Bereit. Zeitbeschleunigung: {self._acceleration}x')

    def _tick(self):
        now_wall = time.monotonic()
        real_dt = now_wall - self._last_wall
        self._last_wall = now_wall
        self._sim_seconds += real_dt * self._acceleration

        msg = Clock()
        msg.clock.sec = int(self._sim_seconds)
        msg.clock.nanosec = int((self._sim_seconds % 1.0) * 1e9)
        self._publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = SimClockPublisher()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
