-- Erlaubt wiederholtes Ausführen per psql -f (löscht alte Tabellen samt Abhängigkeiten)
DROP TABLE IF EXISTS
    t_inventory_transaction, t_process_execution, t_batch, t_component_variant,
    t_transaction_reason, t_warehouse, t_process, t_purchase, t_sale, t_color, t_component
    CASCADE;

-- ===== Ebene 1: keine Fremdschlüssel =====

CREATE TABLE t_component(
    ComponentID SERIAL PRIMARY KEY,
    Name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE t_color(
    ColorID SERIAL PRIMARY KEY,
    Name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE t_purchase(
    PurchaseID SERIAL PRIMARY KEY,
    Date TIMESTAMPTZ NOT NULL,
    Price NUMERIC(10,2) NOT NULL CHECK (Price >= 0),
    Supplier VARCHAR(75) NOT NULL
);

-- Erlöse aus Verkäufen ab Output-Lager -- kein Kunde/Auftrag (siehe Meilenstein 1), daher
-- kein Gegenstück zu Supplier.
CREATE TABLE t_sale(
    SaleID SERIAL PRIMARY KEY,
    Date TIMESTAMPTZ NOT NULL,
    Price NUMERIC(10,2) NOT NULL CHECK (Price >= 0)
);

CREATE TABLE t_process(
    ProcessID SERIAL PRIMARY KEY,
    Name VARCHAR(50) NOT NULL UNIQUE,
    Sequence_number INT NOT NULL UNIQUE CHECK (Sequence_number > 0),
    Description TEXT
);

CREATE TABLE t_warehouse(
    WarehouseID SERIAL PRIMARY KEY,
    Name VARCHAR(50) NOT NULL UNIQUE,
    Capacity_g INT CHECK (Capacity_g IS NULL OR Capacity_g > 0)  -- NULL = unbegrenzt
);

CREATE TABLE t_transaction_reason(
    Transaction_reasonID SERIAL PRIMARY KEY,
    Name VARCHAR(50) NOT NULL UNIQUE
);

-- ===== Ebene 2 =====

CREATE TABLE t_component_variant(
    Component_variantID SERIAL PRIMARY KEY,
    ComponentID INT NOT NULL REFERENCES t_component(ComponentID),
    ColorID INT NOT NULL REFERENCES t_color(ColorID),
    UNIQUE (ComponentID, ColorID)
);

CREATE TABLE t_batch (
    BatchID SERIAL PRIMARY KEY,
    PurchaseID INT NOT NULL REFERENCES t_purchase(PurchaseID),
    Weight_g INT NOT NULL CHECK (Weight_g > 0)
);

-- ===== Ebene 3 =====

CREATE TABLE t_process_execution(
    Process_executionID SERIAL PRIMARY KEY,
    ProcessID INT NOT NULL REFERENCES t_process(ProcessID),
    BatchID INT NOT NULL REFERENCES t_batch(BatchID),
    Start_date TIMESTAMPTZ NOT NULL,
    End_date TIMESTAMPTZ CHECK (End_date >= Start_date),
    Status VARCHAR(20) NOT NULL DEFAULT 'running'
        CHECK (Status IN ('running', 'done', 'aborted')),
    Abort_reason VARCHAR(100),   -- z.B. 'Anlagenausfall' oder 'Manueller Abbruch', nur bei Status='aborted'
    -- laufend <=> noch kein Ende
    CHECK ((Status = 'running') = (End_date IS NULL)),
    -- Grund nur bei Abbruch sinnvoll
    CHECK (Abort_reason IS NULL OR Status = 'aborted')
);

-- ===== Ebene 4 =====

CREATE TABLE t_inventory_transaction(
    Inventory_transactionID SERIAL PRIMARY KEY,
    WarehouseID INT NOT NULL REFERENCES t_warehouse(WarehouseID),
    BatchID INT NOT NULL REFERENCES t_batch(BatchID),
    Transaction_reasonID INT NOT NULL REFERENCES t_transaction_reason(Transaction_reasonID),
    Component_variantID INT REFERENCES t_component_variant(Component_variantID),  -- leer = unsortiert
    Process_executionID INT REFERENCES t_process_execution(Process_executionID),  -- leer = z. B. Einkauf/Verkauf
    SaleID INT REFERENCES t_sale(SaleID),  -- leer = alles außer Verkauf; ein Verkauf kann mehrere Zeilen haben (FIFO über mehrere Chargen)
    Weight_change_g INT,   -- unsortiert: Gewicht
    Quantity_change INT,   -- sortiert: Stückzahl
    Date TIMESTAMPTZ NOT NULL,
    -- genau eins von beiden ist gefüllt
    CHECK ((Weight_change_g IS NULL) <> (Quantity_change IS NULL)),
    -- Stückzahl nur mit Variante, Gewicht nur ohne
    CHECK ((Component_variantID IS NULL) = (Quantity_change IS NULL))
);

-- ===== Bestand: berechnet aus den Buchungen =====

CREATE VIEW v_inventory AS
SELECT
    WarehouseID,
    BatchID,
    Component_variantID,
    SUM(Weight_change_g) AS Weight_g,
    SUM(Quantity_change) AS Quantity
FROM t_inventory_transaction
GROUP BY WarehouseID, BatchID, Component_variantID;
