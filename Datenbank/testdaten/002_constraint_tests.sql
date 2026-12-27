-- Negativ-Tests: prüft, dass die CHECK/UNIQUE/FK-Constraints aus 001_init.sql wirklich greifen.
-- Jeder Block versucht eine ungültige INSERT und erwartet einen Fehler.
-- Kommt der Fehler, wird er abgefangen und "OK: ..." ausgegeben (Daten werden automatisch zurückgerollt).
-- Kommt KEIN Fehler, wird explizit "FAIL: ..." als Fehler geworfen -> in der Ausgabe nach FAIL suchen.
--
-- Läuft unabhängig von 001_testlauf.sql (legt sich nötige Purchase/Batch-Zeilen selbst an).
-- Ausführen: psql <db_url> -v ON_ERROR_STOP=0 -f Datenbank/testdaten/002_constraint_tests.sql

\set ON_ERROR_STOP off

-- 1) t_purchase: Price >= 0
DO $$
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), -10, 'Testlieferant');
    RAISE EXCEPTION 'FAIL: negativer Preis wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: negativer Preis abgelehnt';
END $$;

-- 2) t_process: Sequence_number > 0
DO $$
BEGIN
    INSERT INTO t_process (Name, Sequence_number) VALUES ('Test-Prozess', 0);
    RAISE EXCEPTION 'FAIL: Sequence_number = 0 wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: Sequence_number = 0 abgelehnt';
END $$;

-- 3) t_color: UNIQUE(Name)
DO $$
BEGIN
    INSERT INTO t_color (Name) VALUES ('Rot');
    RAISE EXCEPTION 'FAIL: doppelte Farbe wurde nicht abgelehnt';
EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'OK: doppelte Farbe (UNIQUE) abgelehnt';
END $$;

-- 4) t_batch: Weight_g > 0
DO $$
DECLARE v_purchase_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 0);
    RAISE EXCEPTION 'FAIL: Weight_g = 0 wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: Weight_g = 0 abgelehnt';
END $$;

-- 5) t_process_execution: End_date >= Start_date
DO $$
DECLARE v_purchase_id INT; v_batch_id INT; v_process_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 100) RETURNING BatchID INTO v_batch_id;
    SELECT ProcessID INTO v_process_id FROM t_process WHERE Name = 'Waschen';
    INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, End_date, Status)
    VALUES (v_process_id, v_batch_id, '2026-01-10 12:00', '2026-01-10 11:00', 'done');
    RAISE EXCEPTION 'FAIL: End_date vor Start_date wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: End_date vor Start_date abgelehnt';
END $$;

-- 6) t_process_execution: (Status = 'running') = (End_date IS NULL)
DO $$
DECLARE v_purchase_id INT; v_batch_id INT; v_process_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 100) RETURNING BatchID INTO v_batch_id;
    SELECT ProcessID INTO v_process_id FROM t_process WHERE Name = 'Waschen';
    INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, End_date, Status)
    VALUES (v_process_id, v_batch_id, '2026-01-10 11:00', NULL, 'done');
    RAISE EXCEPTION 'FAIL: Status done ohne End_date wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: Status done ohne End_date abgelehnt';
END $$;

-- 7) t_inventory_transaction: genau eins von Weight_change_g/Quantity_change
DO $$
DECLARE v_purchase_id INT; v_batch_id INT; v_warehouse_id INT; v_reason_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 100) RETURNING BatchID INTO v_batch_id;
    SELECT WarehouseID INTO v_warehouse_id FROM t_warehouse WHERE Name = 'Input-Lager';
    SELECT Transaction_reasonID INTO v_reason_id FROM t_transaction_reason WHERE Name = 'correction';
    INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Weight_change_g, Quantity_change, Date)
    VALUES (v_warehouse_id, v_batch_id, v_reason_id, 100, 5, now());
    RAISE EXCEPTION 'FAIL: gleichzeitig Gewicht und Stückzahl wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: gleichzeitig Gewicht und Stückzahl abgelehnt';
END $$;

-- 8) t_inventory_transaction: Quantity_change nur zusammen mit Component_variantID
DO $$
DECLARE v_purchase_id INT; v_batch_id INT; v_warehouse_id INT; v_reason_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 100) RETURNING BatchID INTO v_batch_id;
    SELECT WarehouseID INTO v_warehouse_id FROM t_warehouse WHERE Name = 'Output-Lager';
    SELECT Transaction_reasonID INTO v_reason_id FROM t_transaction_reason WHERE Name = 'correction';
    INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Quantity_change, Date)
    VALUES (v_warehouse_id, v_batch_id, v_reason_id, 5, now());
    RAISE EXCEPTION 'FAIL: Stückzahl ohne Variante wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: Stückzahl ohne Variante abgelehnt';
END $$;

-- 9) t_inventory_transaction: WarehouseID muss existieren (FK)
DO $$
DECLARE v_purchase_id INT; v_batch_id INT; v_reason_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 100) RETURNING BatchID INTO v_batch_id;
    SELECT Transaction_reasonID INTO v_reason_id FROM t_transaction_reason WHERE Name = 'correction';
    INSERT INTO t_inventory_transaction (WarehouseID, BatchID, Transaction_reasonID, Weight_change_g, Date)
    VALUES (999999, v_batch_id, v_reason_id, 100, now());
    RAISE EXCEPTION 'FAIL: unbekanntes Lager wurde nicht abgelehnt';
EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE 'OK: unbekanntes Lager (FK) abgelehnt';
END $$;

-- 10) t_process_execution: Abort_reason nur zusammen mit Status = 'aborted'
DO $$
DECLARE v_purchase_id INT; v_batch_id INT; v_process_id INT;
BEGIN
    INSERT INTO t_purchase (Date, Price, Supplier) VALUES (now(), 1, 'Testlieferant') RETURNING PurchaseID INTO v_purchase_id;
    INSERT INTO t_batch (PurchaseID, Weight_g) VALUES (v_purchase_id, 100) RETURNING BatchID INTO v_batch_id;
    SELECT ProcessID INTO v_process_id FROM t_process WHERE Name = 'Waschen';
    INSERT INTO t_process_execution (ProcessID, BatchID, Start_date, End_date, Status, Abort_reason)
    VALUES (v_process_id, v_batch_id, '2026-01-10 10:00', '2026-01-10 11:00', 'done', 'Anlagenausfall');
    RAISE EXCEPTION 'FAIL: Abort_reason bei Status done wurde nicht abgelehnt';
EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'OK: Abort_reason bei Status done abgelehnt';
END $$;

\echo '--- Alle 10 Tests durchgelaufen. In der Ausgabe nach "FAIL" suchen. ---'
