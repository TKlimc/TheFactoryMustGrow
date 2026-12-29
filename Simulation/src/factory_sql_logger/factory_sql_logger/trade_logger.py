import json
import select

import psycopg2
import rclpy
from rclpy.duration import Duration
from rclpy.node import Node

from factory_sim import simulation_core
from factory_sim_msgs.srv import GetCurrentPrice

# Zweiphasig: PurchaseID entsteht sofort bei Bestellung (dokumentiert "gekauft, Preis fix,
# noch nicht da"), t_batch + Lagerzugang erst bei tatsächlicher Lieferung (siehe
# _schedule_purchase/_write_purchase). "Bestellt, aber nicht angekommen" ergibt sich daraus
# von selbst: t_purchase ohne zugehörigen t_batch-Eintrag.
_INSERT_PURCHASE_ONLY_SQL = """
INSERT INTO t_purchase (Date, Price, Supplier)
VALUES (now(), %(price)s, %(supplier)s)
RETURNING PurchaseID;
"""

# BatchID entsteht erst hier beim echten INSERT (SERIAL) -- siehe Entscheidungsprotokoll.
_INSERT_BATCH_SQL = """
WITH new_batch AS (
    INSERT INTO t_batch (PurchaseID, Weight_g)
    VALUES (%(purchase_id)s, %(weight_g)s)
    RETURNING BatchID
)
INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Weight_change_g, Date)
SELECT w.WarehouseID, nb.BatchID, r.Transaction_reasonID, %(weight_g)s, now()
FROM new_batch nb, t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Input-Lager' AND r.Name = 'purchase'
RETURNING BatchID;
"""

# Verkauf: Stückzahl (kein Gewicht) ab Output-Lager, kein Kunde/Auftrag (siehe Meilenstein 1).
# Ebenfalls zweiphasig: t_sale entsteht sofort (Verkauf fix, Preis fix), die eigentliche
# Lagerabbuchung erst nach der Versand-Vorbereitungszeit (siehe _handle_verkauf/_fulfill_sale).
# Risiko bewusst nicht gelöst: der Bestand wird erst bei Fälligkeit geprüft, nicht bei
# Bestellung reserviert -- könnte sich durch andere Verkäufe in der Zwischenzeit ändern.
# Für Meilenstein 1 mit einer Person als Bediener vernachlässigbar.
_SELECT_OUTPUT_STOCK_SQL = """
SELECT v.BatchID, v.Component_variantID, v.Quantity
FROM v_inventory v
JOIN t_warehouse w ON w.WarehouseID = v.WarehouseID
WHERE w.Name = 'Output-Lager' AND v.Quantity > 0
ORDER BY v.BatchID ASC;
"""

_INSERT_SALE_SQL = """
INSERT INTO t_sale (Date, Price)
VALUES (now(), %(price)s)
RETURNING SaleID;
"""

_INSERT_SALE_TRANSACTION_SQL = """
INSERT INTO t_inventory_transaction
    (WarehouseID, BatchID, Transaction_reasonID, Component_variantID, SaleID, Quantity_change, Date)
SELECT w.WarehouseID, %(batch_id)s, r.Transaction_reasonID, %(component_variant_id)s, %(sale_id)s, %(quantity_change)s, now()
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Output-Lager' AND r.Name = 'sale';
"""


class TradeLogger(Node):
    """Hört auf NOTIFY 'einkauf'/'verkauf' in Postgres, fragt den Preis bei ROS ab, bucht in SQL."""

    def __init__(self):
        super().__init__('trade_logger')

        self.declare_parameter('db_url', 'postgresql://factory:factory@localhost:5432/factorymustgrow')
        db_url = self.get_parameter('db_url').value

        self._conn = psycopg2.connect(db_url)
        self._conn.autocommit = True
        with self._conn.cursor() as cur:
            cur.execute('LISTEN einkauf;')
            cur.execute('LISTEN verkauf;')

        self._price_client = self.create_client(GetCurrentPrice, 'get_current_price')

        # Bestellte, aber noch nicht gelieferte Einkäufe -- siehe _handle_einkauf/_poll_pending_purchases.
        # Liste von dicts: {'fire_at': rclpy.time.Time, 'purchase_id': int, 'weight_g': int}
        self._pending_purchases = []

        # Verkaufte, aber noch nicht versandte Posten -- siehe _handle_verkauf/_poll_pending_sales.
        # Liste von dicts: {'fire_at': rclpy.time.Time, 'sale_id': int, 'quantity': int}
        self._pending_sales = []

        self._poll_timer = self.create_timer(0.5, self._poll_notifies)
        self.get_logger().info("Bereit. Höre auf NOTIFY 'einkauf'/'verkauf' in Postgres.")

    def _poll_notifies(self):
        if select.select([self._conn], [], [], 0) != ([], [], []):
            self._conn.poll()
            while self._conn.notifies:
                notify = self._conn.notifies.pop(0)
                if notify.channel == 'einkauf':
                    self._handle_einkauf(notify.payload)
                elif notify.channel == 'verkauf':
                    self._handle_verkauf(notify.payload)
        self._poll_pending_purchases()
        self._poll_pending_sales()

    # ===== Einkauf =====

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
        future.add_done_callback(lambda f: self._schedule_purchase(f, weight_g, supplier))

    def _schedule_purchase(self, price_future, weight_g: int, supplier: str):
        # Preis wird bei Bestellung fixiert, t_purchase entsteht sofort (dokumentiert "gekauft,
        # noch nicht da"). Nur die Batch-Entstehung (= Lieferung) verzögert sich um die
        # Lieferzeit. Kein sleep_for hier: >1 Woche Sim-Zeit würde den einzigen Node-Thread
        # blockweise lahmlegen, daher nicht-blockierend über Pending-Liste.
        price_per_kg = price_future.result().price
        total_price = round(price_per_kg * weight_g / 1000.0, 2)

        with self._conn.cursor() as cur:
            cur.execute(_INSERT_PURCHASE_ONLY_SQL, {'price': total_price, 'supplier': supplier})
            purchase_id = cur.fetchone()[0]

        fire_at = self.get_clock().now() + Duration(seconds=simulation_core.purchase_delivery_delay_s())
        self._pending_purchases.append({
            'fire_at': fire_at,
            'purchase_id': purchase_id,
            'weight_g': weight_g,
        })
        self.get_logger().info(
            f'Einkauf bestellt: Purchase {purchase_id}, {weight_g}g von "{supplier}" '
            f'für {total_price:.2f} EUR, Lieferung erwartet.'
        )

    def _poll_pending_purchases(self):
        now = self.get_clock().now()
        still_pending = []
        for pending in self._pending_purchases:
            if pending['fire_at'] <= now:
                self._write_purchase(pending)
            else:
                still_pending.append(pending)
        self._pending_purchases = still_pending

    def _write_purchase(self, pending: dict):
        with self._conn.cursor() as cur:
            cur.execute(_INSERT_BATCH_SQL, {
                'purchase_id': pending['purchase_id'],
                'weight_g': pending['weight_g'],
            })
            batch_id = cur.fetchone()[0]

        self.get_logger().info(
            f'Einkauf geliefert: Batch {batch_id} (Purchase {pending["purchase_id"]}), '
            f'{pending["weight_g"]}g eingelagert'
        )

    # ===== Verkauf =====

    def _handle_verkauf(self, payload_json: str):
        try:
            payload = json.loads(payload_json)
            quantity = int(payload['quantity'])
            if quantity <= 0:
                raise ValueError('quantity muss > 0 sein')
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.get_logger().error(f'Ungültige Verkauf-Nachricht ignoriert: {payload_json!r} ({e})')
            return

        if not self._price_client.wait_for_service(timeout_sec=5.0):
            self.get_logger().error('price_service nicht erreichbar, Verkauf abgebrochen.')
            return

        request = GetCurrentPrice.Request(kind='verkauf')
        future = self._price_client.call_async(request)
        future.add_done_callback(lambda f: self._schedule_sale(f, quantity))

    def _schedule_sale(self, price_future, quantity: int):
        # 'verkauf'-Preis ist EUR/Stück (Output-Lager führt sortierte Ware in Quantity_change),
        # anders als 'kauf' = EUR/kg Rohware. Preis wird bei Verkauf fixiert, t_sale entsteht
        # sofort (dokumentiert "verkauft, noch nicht raus"). Die Lagerabbuchung verzögert sich
        # um die Versand-Vorbereitungszeit (siehe _poll_pending_sales/_fulfill_sale).
        price_per_unit = price_future.result().price
        total_price = round(price_per_unit * quantity, 2)

        with self._conn.cursor() as cur:
            cur.execute(_INSERT_SALE_SQL, {'price': total_price})
            sale_id = cur.fetchone()[0]

        fire_at = self.get_clock().now() + Duration(seconds=simulation_core.DEFAULT_DURATIONS_S['Versand'])
        self._pending_sales.append({
            'fire_at': fire_at,
            'sale_id': sale_id,
            'quantity': quantity,
        })
        self.get_logger().info(
            f'Verkauf fixiert: Sale {sale_id}, {quantity} Stück für {total_price:.2f} EUR, '
            f'Versand wird vorbereitet.'
        )

    def _poll_pending_sales(self):
        now = self.get_clock().now()
        still_pending = []
        for pending in self._pending_sales:
            if pending['fire_at'] <= now:
                self._fulfill_sale(pending)
            else:
                still_pending.append(pending)
        self._pending_sales = still_pending

    def _fulfill_sale(self, pending: dict):
        sale_id = pending['sale_id']
        quantity = pending['quantity']

        with self._conn.cursor() as cur:
            cur.execute(_SELECT_OUTPUT_STOCK_SQL)
            available = cur.fetchall()

        remaining = quantity
        withdrawals = []
        for batch_id, component_variant_id, stock_qty in available:
            if remaining <= 0:
                break
            take = min(remaining, stock_qty)
            withdrawals.append((batch_id, component_variant_id, take))
            remaining -= take

        if remaining > 0:
            self.get_logger().error(
                f'Versand (Sale {sale_id}) abgebrochen: {quantity} Stück angefragt, nur '
                f'{quantity - remaining} im Output-Lager verfügbar.'
            )
            return

        with self._conn.cursor() as cur:
            cur.execute('BEGIN;')
            try:
                for batch_id, component_variant_id, take in withdrawals:
                    cur.execute(_INSERT_SALE_TRANSACTION_SQL, {
                        'batch_id': batch_id,
                        'component_variant_id': component_variant_id,
                        'sale_id': sale_id,
                        'quantity_change': -take,
                    })
                cur.execute('COMMIT;')
            except Exception:
                cur.execute('ROLLBACK;')
                raise

        self.get_logger().info(f'Versand (Sale {sale_id}) gebucht: {quantity} Stück')


def main(args=None):
    rclpy.init(args=args)
    node = TradeLogger()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
