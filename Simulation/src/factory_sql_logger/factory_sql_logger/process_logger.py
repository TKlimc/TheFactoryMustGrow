"""Einmaliges CLI-Tool: löst eine ProcessExecution-Action aus und dokumentiert sie in SQL.

Simuliert den künftigen realen Auslöser (Mitarbeiter an der Station) -- ROS2-Actions liefern
ihr Ergebnis nur an den Aufrufer zurück, daher kombiniert dieses Tool Action-Client und
SQL-Schreiber in einem, statt dass ein separater Node "mithören" könnte.

Aufruf: ros2 run factory_sql_logger process_logger --process Waschen --batch-id 5
"""

import argparse
import sys

import psycopg2
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.utilities import remove_ros_args

from factory_sim import simulation_core
from factory_sim_msgs.action import ProcessExecution

_SELECT_PROCESS_ID_SQL = "SELECT ProcessID FROM t_process WHERE Name = %(process_name)s;"

_INSERT_PROCESS_EXECUTION_START_SQL = """
INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, Status)
VALUES (%(process_id)s, %(batch_id)s, now(), 'running')
RETURNING Process_executionID;
"""

_UPDATE_PROCESS_EXECUTION_DONE_SQL = """
UPDATE t_process_execution SET End_date = now(), Status = 'done'
WHERE Process_executionID = %(pe_id)s;
"""

_UPDATE_PROCESS_EXECUTION_ABORTED_SQL = """
UPDATE t_process_execution SET End_date = now(), Status = 'aborted', Abort_reason = %(reason)s
WHERE Process_executionID = %(pe_id)s;
"""

_SELECT_BATCH_WEIGHT_SQL = """
SELECT COALESCE(SUM(v.Weight_g), 0)
FROM v_inventory v
JOIN t_warehouse w ON w.WarehouseID = v.WarehouseID
WHERE w.Name = %(warehouse_name)s AND v.BatchID = %(batch_id)s;
"""

_INSERT_WEIGHT_TRANSACTION_SQL = """
INSERT INTO t_inventory_transaction
    (WarehouseID, BatchID, Transaction_reasonID, Process_executionID, Weight_change_g, Date)
SELECT w.WarehouseID, %(batch_id)s, r.Transaction_reasonID, %(pe_id)s, %(weight_change_g)s, now()
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = %(warehouse_name)s AND r.Name = %(reason_name)s;
"""

_SELECT_COMPONENT_VARIANTS_SQL = "SELECT Component_variantID FROM t_component_variant ORDER BY Component_variantID;"

_INSERT_QUANTITY_TRANSACTION_SQL = """
INSERT INTO t_inventory_transaction
    (WarehouseID, BatchID, Transaction_reasonID, Component_variantID, Process_executionID, Quantity_change, Date)
SELECT w.WarehouseID, %(batch_id)s, r.Transaction_reasonID, %(component_variant_id)s, %(pe_id)s, %(quantity_change)s, now()
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = %(warehouse_name)s AND r.Name = %(reason_name)s;
"""

# Quell-/Ziel-Lager pro Prozess -- Sortieren wandelt zusätzlich Gewicht in Stückzahl um
# (siehe _book_sortieren), hat deshalb keinen festen Gewichts-Zielwert.
_PROCESS_WAREHOUSES = {
    'Waschen': {'source': 'Input-Lager', 'target': 'Trocknungslager'},
    'Trocknen': {'source': 'Trocknungslager', 'target': 'Trocknungslager'},
    'Sortieren': {'source': 'Trocknungslager', 'target': 'Output-Lager'},
}


class ProcessLogger(Node):

    def __init__(self, process_name: str, batch_id: int):
        super().__init__('process_logger')
        self._process_name = process_name
        self._batch_id = batch_id

        self.declare_parameter('db_url', 'postgresql://factory:factory@localhost:5432/factorymustgrow')
        db_url = self.get_parameter('db_url').value
        self._conn = psycopg2.connect(db_url)
        self._conn.autocommit = True

        self._action_client = ActionClient(self, ProcessExecution, 'process_execution')

    def run(self) -> bool:
        if self._process_name not in _PROCESS_WAREHOUSES:
            self.get_logger().error(
                f'Unbekannter Prozess: {self._process_name!r} (erwartet: '
                f'{", ".join(_PROCESS_WAREHOUSES)})'
            )
            return False

        process_id = self._lookup_process_id()
        if process_id is None:
            self.get_logger().error(f'Prozess "{self._process_name}" nicht in t_process gefunden.')
            return False

        pe_id = self._start_process_execution(process_id)
        self.get_logger().info(
            f'Process_execution {pe_id} gestartet: {self._process_name} auf Batch {self._batch_id}'
        )

        if not self._action_client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error('process_execution_server nicht erreichbar.')
            self._abort_process_execution(pe_id, 'process_execution_server nicht erreichbar')
            return False

        goal_msg = ProcessExecution.Goal()
        goal_msg.batch_id = self._batch_id
        goal_msg.process_name = self._process_name

        send_goal_future = self._action_client.send_goal_async(goal_msg, feedback_callback=self._on_feedback)
        rclpy.spin_until_future_complete(self, send_goal_future)
        goal_handle = send_goal_future.result()

        if not goal_handle.accepted:
            self.get_logger().error('Goal abgelehnt.')
            self._abort_process_execution(pe_id, 'Goal abgelehnt')
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        result = result_future.result().result

        if result.status == 'done':
            self._finish_process_execution(pe_id)
            self._book_result(pe_id)
            self.get_logger().info(
                f'Process_execution {pe_id} fertig: {self._process_name} auf Batch {self._batch_id}'
            )
            return True

        self._abort_process_execution(pe_id, result.reason)
        self.get_logger().info(f'Process_execution {pe_id} abgebrochen: {result.reason}')
        return False

    def _on_feedback(self, feedback_msg):
        self.get_logger().info(f'Fortschritt: {feedback_msg.feedback.progress:.0%}')

    def _lookup_process_id(self):
        with self._conn.cursor() as cur:
            cur.execute(_SELECT_PROCESS_ID_SQL, {'process_name': self._process_name})
            row = cur.fetchone()
            return row[0] if row else None

    def _start_process_execution(self, process_id: int) -> int:
        with self._conn.cursor() as cur:
            cur.execute(_INSERT_PROCESS_EXECUTION_START_SQL, {
                'process_id': process_id,
                'batch_id': self._batch_id,
            })
            return cur.fetchone()[0]

    def _finish_process_execution(self, pe_id: int):
        with self._conn.cursor() as cur:
            cur.execute(_UPDATE_PROCESS_EXECUTION_DONE_SQL, {'pe_id': pe_id})

    def _abort_process_execution(self, pe_id: int, reason: str):
        with self._conn.cursor() as cur:
            cur.execute(_UPDATE_PROCESS_EXECUTION_ABORTED_SQL, {'pe_id': pe_id, 'reason': reason})

    def _book_result(self, pe_id: int):
        warehouses = _PROCESS_WAREHOUSES[self._process_name]
        source = warehouses['source']
        target = warehouses['target']

        with self._conn.cursor() as cur:
            cur.execute(_SELECT_BATCH_WEIGHT_SQL, {'warehouse_name': source, 'batch_id': self._batch_id})
            weight_g = cur.fetchone()[0]

        if weight_g <= 0:
            self.get_logger().error(
                f'Keine Charge {self._batch_id} mit Gewicht > 0 in "{source}" gefunden -- keine Buchung.'
            )
            return

        with self._conn.cursor() as cur:
            cur.execute('BEGIN;')
            try:
                cur.execute(_INSERT_WEIGHT_TRANSACTION_SQL, {
                    'batch_id': self._batch_id, 'pe_id': pe_id, 'warehouse_name': source,
                    'reason_name': 'process_consume', 'weight_change_g': -weight_g,
                })
                if self._process_name == 'Sortieren':
                    self._book_sortieren(cur, pe_id, weight_g, target)
                else:
                    loss_fraction = simulation_core.DEFAULT_LOSS_FRACTION[self._process_name]
                    output_weight_g = round(weight_g * (1 - loss_fraction))
                    cur.execute(_INSERT_WEIGHT_TRANSACTION_SQL, {
                        'batch_id': self._batch_id, 'pe_id': pe_id, 'warehouse_name': target,
                        'reason_name': 'process_output', 'weight_change_g': output_weight_g,
                    })
                cur.execute('COMMIT;')
            except Exception:
                cur.execute('ROLLBACK;')
                raise

    def _book_sortieren(self, cur, pe_id: int, weight_g: int, target: str):
        # Gewicht -> Stückzahl, gleichmäßig auf alle existierenden Varianten verteilt
        # (funktioniert unabhängig von der Anzahl Farben/Komponenten, nicht hartkodiert).
        cur.execute(_SELECT_COMPONENT_VARIANTS_SQL)
        variant_ids = [row[0] for row in cur.fetchall()]
        total_pieces = int(weight_g / simulation_core.DEFAULT_WEIGHT_PER_PIECE_G)
        base, remainder = divmod(total_pieces, len(variant_ids))

        for i, variant_id in enumerate(variant_ids):
            quantity = base + (1 if i < remainder else 0)
            if quantity <= 0:
                continue
            cur.execute(_INSERT_QUANTITY_TRANSACTION_SQL, {
                'batch_id': self._batch_id, 'pe_id': pe_id, 'warehouse_name': target,
                'reason_name': 'process_output', 'component_variant_id': variant_id,
                'quantity_change': quantity,
            })


def main(args=None):
    rclpy.init(args=args)

    parser = argparse.ArgumentParser(description='Löst eine ProcessExecution aus und dokumentiert sie in SQL.')
    parser.add_argument('--process', required=True, help='Waschen, Trocknen oder Sortieren')
    parser.add_argument('--batch-id', required=True, type=int)
    parsed = parser.parse_args(remove_ros_args(args=sys.argv)[1:])

    node = ProcessLogger(parsed.process, parsed.batch_id)
    try:
        success = node.run()
    finally:
        node.destroy_node()
        rclpy.shutdown()

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
