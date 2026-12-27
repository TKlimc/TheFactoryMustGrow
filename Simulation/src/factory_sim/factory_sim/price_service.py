import rclpy
from rclpy.node import Node

from factory_sim_msgs.srv import GetCurrentPrice
from factory_sim import simulation_core


def _start_param(kind: str) -> str:
    return f'start_price.{kind}'


class PriceService(Node):

    def __init__(self):
        super().__init__('price_service')

        self.declare_parameter('mu', simulation_core.DEFAULT_PRICE_MU)
        self.declare_parameter('sigma', simulation_core.DEFAULT_PRICE_SIGMA)
        self.declare_parameter('tick_s', simulation_core.DEFAULT_PRICE_TICK_S)
        for kind, default_start in simulation_core.DEFAULT_PRICE_START.items():
            self.declare_parameter(_start_param(kind), default_start)

        self._mu = self.get_parameter('mu').value
        self._sigma = self.get_parameter('sigma').value
        tick_s = self.get_parameter('tick_s').value

        self._prices = {
            kind: self.get_parameter(_start_param(kind)).value
            for kind in simulation_core.DEFAULT_PRICE_START
        }

        self._timer = self.create_timer(tick_s, self._tick)
        self._service = self.create_service(
            GetCurrentPrice, 'get_current_price', self._handle_request
        )
        self.get_logger().info(f'Bereit. Start-Preise: {self._prices} (Tick alle {tick_s:.0f}s)')

    def _tick(self):
        for kind, price in self._prices.items():
            self._prices[kind] = simulation_core.next_price(price, self._mu, self._sigma)
        self.get_logger().debug(f'Preise aktualisiert: {self._prices}')

    def _handle_request(self, request, response):
        if request.kind not in self._prices:
            self.get_logger().warn(f'Unbekannte Preisart angefragt: {request.kind}')
            response.price = 0.0
            return response
        response.price = self._prices[request.kind]
        return response


def main(args=None):
    rclpy.init(args=args)
    node = PriceService()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
