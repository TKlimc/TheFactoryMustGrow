-- Testdurchlauf Meilenstein 1: ein Batch komplett durch die Linie
-- Input-Lager -> Waschen -> Trocknungslager -> Trocknen -> Sortieren -> Output-Lager
--
-- Voraussetzung: 001_init.sql + 002_stammdaten.sql sind geladen.
-- Ausführen: psql <db_url> -v ON_ERROR_STOP=1 -f Datenbank/testdaten/001_testlauf.sql
-- Für einen sauberen Stand vorher `just db-reset`, sonst entsteht ein weiterer Batch.
--
-- Nutzt psql \gset, um IDs aus RETURNING in den folgenden Statements wiederzuverwenden.

BEGIN;

-- ===== Einkauf =====

INSERT INTO t_purchase (Date, Price, Supplier)
VALUES ('2026-01-10 09:00+01', 50.00, 'Resteverwertung GmbH')
RETURNING PurchaseID AS purchase_id \gset

INSERT INTO t_batch (PurchaseID, Weight_g)
VALUES (:purchase_id, 5000)
RETURNING BatchID AS batch_id \gset

INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Weight_change_g, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, 5000, '2026-01-10 09:05+01'
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Input-Lager' AND r.Name = 'purchase';

-- ===== Waschen =====

INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, End_date, Status)
SELECT ProcessID, :batch_id, '2026-01-10 10:00+01', '2026-01-10 11:00+01', 'done'
FROM t_process WHERE Name = 'Waschen'
RETURNING Process_executionID AS pe_id \gset

INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Process_executionID, Weight_change_g, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, :pe_id, -5000, '2026-01-10 11:00+01'
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Input-Lager' AND r.Name = 'process_consume';

-- 50 g Schmutz beim Waschen verloren
INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Process_executionID, Weight_change_g, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, :pe_id, 4950, '2026-01-10 11:00+01'
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Trocknungslager' AND r.Name = 'process_output';

-- ===== Trocknen =====

INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, End_date, Status)
SELECT ProcessID, :batch_id, '2026-01-10 11:15+01', '2026-01-10 15:15+01', 'done'
FROM t_process WHERE Name = 'Trocknen'
RETURNING Process_executionID AS pe_id \gset

INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Process_executionID, Weight_change_g, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, :pe_id, -4950, '2026-01-10 15:15+01'
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Trocknungslager' AND r.Name = 'process_consume';

-- 250 g Wasser beim Trocknen verloren
INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Process_executionID, Weight_change_g, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, :pe_id, 4700, '2026-01-10 15:15+01'
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Trocknungslager' AND r.Name = 'process_output';

-- ===== Sortieren =====

INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, End_date, Status)
SELECT ProcessID, :batch_id, '2026-01-10 15:30+01', '2026-01-10 17:00+01', 'done'
FROM t_process WHERE Name = 'Sortieren'
RETURNING Process_executionID AS pe_id \gset

-- Charge verlässt als Gewicht das Trocknungslager
INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Process_executionID, Weight_change_g, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, :pe_id, -4700, '2026-01-10 17:00+01'
FROM t_warehouse w, t_transaction_reason r
WHERE w.Name = 'Trocknungslager' AND r.Name = 'process_consume';

-- Sortiertes Ergebnis kommt stückweise je Farbe ins Output-Lager (2x4 Stein ~2,5 g/Stück, 4700 g -> 1880 Stück)
INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Component_variantID, Process_executionID, Quantity_change, Date)
SELECT w.WarehouseID, :batch_id, r.Transaction_reasonID, cv.Component_variantID, :pe_id, q.menge, '2026-01-10 17:00+01'
FROM t_warehouse w, t_transaction_reason r,
     t_component_variant cv JOIN t_color co ON cv.ColorID = co.ColorID,
     (VALUES ('Rot', 620), ('Grün', 630), ('Blau', 630)) AS q(farbe, menge)
WHERE w.Name = 'Output-Lager' AND r.Name = 'process_output' AND co.Name = q.farbe;

COMMIT;
