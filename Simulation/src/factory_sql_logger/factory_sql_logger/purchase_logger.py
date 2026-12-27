import json
import select

import psycopg2
import rclpy
from rclpy.node import Node

from factory_sim_msgs.srv import GetCurrentPrice

# Ein Statement, atomar: Einkauf + Batch + Lagerzugang in einem Rutsch.
# BatchID entsteht erst hier beim echten INSERT (SERIAL) -- siehe Entscheidungsprotokoll.
_INSERT_PURCHASE_SQL = """
WITH new_purchase AS (
    INSERT INTO t_purchase (Date, Price, Supplier)
    VALUES (now(), %(price)s, %(supplier)s)
    RETURNING PurchaseID
), new_batch AS (
    INSERT INTO t_batch (PurchaseID, Weight_g)
    SELECT PurchaseID, %(weight_g)s FROM new_purchase
    RETURNING BatchID
)
INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Weight_change_g, Date)
SELECT w.WarehouseID, nb.BatchID, r.Transaction_reasonID, %(weight_g)s, now()
FROM new_batch nb, t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Input-Lager' AND r.Name = 'purchase'
RETURNING BatchID;
"""


class PurchaseLogger(Node):
    """Hört auf NOTIFY 'einkauf' in Postgres, fragt den Preis bei ROS ab, schreibt den Einkauf in SQL."""

    def __init__(self):
        super().__init__('purchase_logger')

        self.declare_parameter('db_url', 'postgresql://factory:factory@localhost:5432/factorymustgrow')
        db_url = self.get_parameter('db_url').value

        self._conn = psycopg2.connect(db_url)
        self._conn.autocommit = True
        with self._conn.cursor() as cur:
            cur.execute('LISTEN einkauf;')

        self._price_client = self.create_client(GetCurrentPrice, 'get_current_price')

        self._poll_timer = self.create_timer(0.5, self._poll_notifies)
        self.get_logger().info("Bereit. Höre auf NOTIFY 'einkauf' in Postgres.")

    def _poll_notifies(self):
        if select.select([self._conn], [], [], 0) == ([], [], []):
            return
        self._conn.poll()
        while self._conn.notifies:
            notify = self._conn.notifies.pop(0)
            self._handle_einkauf(notify.payload)

    def _handle_einkauf(self, payload_json: str):
        try:
            payload = json.loads(payload_json)
            weight_g = int(payload['weight_g'])
            supplier = str(payload['supplier'])
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.get_logger().error(f'Ungültige Einkauf-Nachricht ignoriert: {payload_json!r} ({e})')
            return

        if not self._price_client.wait_for_service(timeout_sec=5.0):
            self.get_logger().error('price_service nicht erreichbar, Einkauf abgebrochen.')
            return

        request = GetCurrentPrice.Request(kind='kauf')
        future = self._price_client.call_async(request)
        future.add_done_callback(lambda f: self._write_purchase(f, weight_g, supplier))

    def _write_purchase(self, price_future, weight_g: int, supplier: str):
        price_per_kg = price_future.result().price
        total_price = round(price_per_kg * weight_g / 1000.0, 2)

        with self._conn.cursor() as cur:
            cur.execute(_INSERT_PURCHASE_SQL, {
                'price': total_price,
                'supplier': supplier,
                'weight_g': weight_g,
            })
            batch_id = cur.fetchone()[0]

        self.get_logger().info(
            f'Einkauf gebucht: Batch {batch_id}, {weight_g}g von "{supplier}" für {total_price:.2f} EUR'
        )


def main(args=None):
    rclpy.init(args=args)
    node = PurchaseLogger()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
