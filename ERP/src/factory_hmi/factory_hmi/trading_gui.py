"""Eigenständiges Tkinter-Fenster: Trading-Arbeitsplatz der Einkaufsabteilung.

Zeigt den aktuellen Markt-Einkaufs-/Verkaufspreis (ROS price_service, Package
factory_sim) sowie den Lagerbestand (direkt aus Postgres, wie eine echte Firma ihr
ERP befragt -- nicht über ROS) und löst Käufe/Verkäufe über denselben NOTIFY-Kanal
aus wie trade_logger.py (Package factory_sql_logger).
"""

import json
import threading
import tkinter as tk
from tkinter import ttk

import psycopg2
import rclpy
from rclpy.node import Node

from factory_sim_msgs.srv import GetCurrentPrice

PRICE_POLL_MS = 1000
STOCK_POLL_MS = 1000
AUTO_BUY_POLL_MS = 5000

_SELECT_INPUT_STOCK_SQL = """
SELECT
    COALESCE((SELECT SUM(v.Weight_g) FROM v_inventory v WHERE v.WarehouseID = w.WarehouseID), 0),
    w.Capacity_g
FROM t_warehouse w
WHERE w.Name = 'Input-Lager';
"""

_SELECT_OUTPUT_STOCK_SQL = """
SELECT COALESCE(SUM(v.Quantity), 0)
FROM v_inventory v
JOIN t_warehouse w ON w.WarehouseID = v.WarehouseID
WHERE w.Name = 'Output-Lager';
"""


class TradingGuiNode(Node):
    """Dünner ROS-Wrapper: nur der price_service-Client, keine Simulationslogik."""

    def __init__(self):
        super().__init__('trading_gui')
        self.declare_parameter('db_url', 'postgresql://factory:factory@localhost:5432/factorymustgrow')
        self._client = self.create_client(GetCurrentPrice, 'get_current_price')

    @property
    def db_url(self) -> str:
        return self.get_parameter('db_url').value

    def get_price_async(self, kind: str, callback):
        if not self._client.service_is_ready():
            callback(None)
            return
        future = self._client.call_async(GetCurrentPrice.Request(kind=kind))
        future.add_done_callback(lambda f: callback(f.result().price))


class TradingGui:

    def __init__(self, root: tk.Tk, node: TradingGuiNode):
        self._root = root
        self._node = node
        self._conn = psycopg2.connect(node.db_url)
        self._conn.autocommit = True

        self._input_stock_g = 0
        self._input_capacity_g = None

        self._build_ui()
        self._poll_prices()
        self._poll_stock()
        self._poll_auto_buy()

    def _build_ui(self):
        self._root.title('Einkauf & Verkauf')
        padding = {'padx': 8, 'pady': 4}

        price_frame = ttk.LabelFrame(self._root, text='Marktpreis')
        price_frame.grid(row=0, column=0, sticky='ew', **padding)
        ttk.Label(price_frame, text='Einkaufspreis:').grid(row=0, column=0, sticky='w')
        self._kauf_label = ttk.Label(price_frame, text='–')
        self._kauf_label.grid(row=0, column=1, sticky='w')
        ttk.Label(price_frame, text='Verkaufspreis:').grid(row=1, column=0, sticky='w')
        self._verkauf_label = ttk.Label(price_frame, text='–')
        self._verkauf_label.grid(row=1, column=1, sticky='w')

        stock_frame = ttk.LabelFrame(self._root, text='Lagerbestand')
        stock_frame.grid(row=1, column=0, sticky='ew', **padding)
        ttk.Label(stock_frame, text='Input-Lager:').grid(row=0, column=0, sticky='w')
        self._input_label = ttk.Label(stock_frame, text='–')
        self._input_label.grid(row=0, column=1, sticky='w')
        ttk.Label(stock_frame, text='Output-Lager:').grid(row=1, column=0, sticky='w')
        self._output_label = ttk.Label(stock_frame, text='–')
        self._output_label.grid(row=1, column=1, sticky='w')

        buy_frame = ttk.LabelFrame(self._root, text='Einkauf')
        buy_frame.grid(row=2, column=0, sticky='ew', **padding)
        ttk.Label(buy_frame, text='Gewicht (g):').grid(row=0, column=0, sticky='w')
        self._weight_entry = ttk.Entry(buy_frame, width=10)
        self._weight_entry.insert(0, '5000')
        self._weight_entry.grid(row=0, column=1, sticky='w')
        ttk.Label(buy_frame, text='Lieferant:').grid(row=1, column=0, sticky='w')
        self._supplier_entry = ttk.Entry(buy_frame, width=20)
        self._supplier_entry.insert(0, 'Resteverwertung GmbH')
        self._supplier_entry.grid(row=1, column=1, sticky='w')
        ttk.Button(buy_frame, text='Einkaufen', command=self._on_buy_clicked).grid(
            row=2, column=0, columnspan=2, sticky='ew', pady=(4, 0))

        self._auto_buy_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            buy_frame, text='Automatischer Einkauf (sobald Input-Lager Kapazität hat)',
            variable=self._auto_buy_var,
        ).grid(row=3, column=0, columnspan=2, sticky='w', pady=(4, 0))

        sell_frame = ttk.LabelFrame(self._root, text='Verkauf')
        sell_frame.grid(row=3, column=0, sticky='ew', **padding)
        ttk.Label(sell_frame, text='Stückzahl:').grid(row=0, column=0, sticky='w')
        self._quantity_entry = ttk.Entry(sell_frame, width=10)
        self._quantity_entry.insert(0, '100')
        self._quantity_entry.grid(row=0, column=1, sticky='w')
        ttk.Button(sell_frame, text='Verkaufen', command=self._on_sell_clicked).grid(
            row=1, column=0, columnspan=2, sticky='ew', pady=(4, 0))

        self._status_label = ttk.Label(self._root, text='', foreground='gray')
        self._status_label.grid(row=4, column=0, sticky='w', **padding)

    # ===== Preis & Bestand (lesend) =====

    def _poll_prices(self):
        self._node.get_price_async('kauf', lambda p: self._root.after(0, lambda: self._set_price(self._kauf_label, p, 'EUR/kg')))
        self._node.get_price_async('verkauf', lambda p: self._root.after(0, lambda: self._set_price(self._verkauf_label, p, 'EUR/Stück')))
        self._root.after(PRICE_POLL_MS, self._poll_prices)

    def _set_price(self, label: ttk.Label, price, unit: str):
        if price is not None:
            label.config(text=f'{price:.2f} {unit}')

    def _poll_stock(self):
        try:
            with self._conn.cursor() as cur:
                cur.execute(_SELECT_INPUT_STOCK_SQL)
                self._input_stock_g, self._input_capacity_g = cur.fetchone()
                cur.execute(_SELECT_OUTPUT_STOCK_SQL)
                output_stock = cur.fetchone()[0]
        except psycopg2.Error as e:
            self._node.get_logger().error(f'DB-Fehler beim Bestand-Abfragen: {e}')
            self._root.after(STOCK_POLL_MS, self._poll_stock)
            return

        cap_text = f'{self._input_capacity_g} g' if self._input_capacity_g is not None else 'unbegrenzt'
        self._input_label.config(text=f'{self._input_stock_g} g / {cap_text}')
        self._output_label.config(text=f'{output_stock} Stück')

        self._root.after(STOCK_POLL_MS, self._poll_stock)

    # ===== Einkauf (schreibend) =====

    def _poll_auto_buy(self):
        if self._auto_buy_var.get():
            weight_g = self._read_int(self._weight_entry)
            has_room = (
                self._input_capacity_g is None
                or (weight_g is not None and self._input_stock_g + weight_g <= self._input_capacity_g)
            )
            if weight_g and has_room:
                self._trigger_purchase()
        self._root.after(AUTO_BUY_POLL_MS, self._poll_auto_buy)

    def _on_buy_clicked(self):
        self._trigger_purchase()

    def _trigger_purchase(self):
        weight_g = self._read_int(self._weight_entry)
        supplier = self._supplier_entry.get().strip()
        if not weight_g or weight_g <= 0 or not supplier:
            self._status_label.config(text='Ungültige Eingabe für Einkauf.')
            return
        payload = json.dumps({'weight_g': weight_g, 'supplier': supplier})
        with self._conn.cursor() as cur:
            cur.execute("SELECT pg_notify('einkauf', %s);", (payload,))
        self._status_label.config(text=f'Einkauf ausgelöst: {weight_g}g von "{supplier}"')

    # ===== Verkauf (schreibend) =====

    def _on_sell_clicked(self):
        quantity = self._read_int(self._quantity_entry)
        if not quantity or quantity <= 0:
            self._status_label.config(text='Ungültige Eingabe für Verkauf.')
            return
        payload = json.dumps({'quantity': quantity})
        with self._conn.cursor() as cur:
            cur.execute("SELECT pg_notify('verkauf', %s);", (payload,))
        self._status_label.config(text=f'Verkauf ausgelöst: {quantity} Stück')

    @staticmethod
    def _read_int(entry: ttk.Entry):
        try:
            return int(entry.get())
        except ValueError:
            return None


def main(args=None):
    rclpy.init(args=args)
    node = TradingGuiNode()
    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()

    root = tk.Tk()
    TradingGui(root, node)
    try:
        root.mainloop()
    finally:
        rclpy.shutdown()
        spin_thread.join(timeout=1.0)
        node.destroy_node()


if __name__ == '__main__':
    main()
