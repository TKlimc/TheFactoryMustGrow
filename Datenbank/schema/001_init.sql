CREATE TABLE t_component(
    ComponentID SERIAL PRIMARY KEY,
    Name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE t_color(
    t_color SERIAL PRIMARY KEY,
);

CREATE TABLE t_purchase(
    Purchase SERIAL PRIMARY KEY,
);

CREATE TABLE t_process(
    ProcessID SERIAL PRIMARY KEY,
);

CREATE TABLE t_warehouse(
    WarehouseID SERIAL PRIMARY KEY,
);

CREATE TABLE t_transaction_reason(
    Transaction_reasonID SERIAL PRIMARY KEY,
);

CREATE TABLE t_component_variant(
    Component_variantID SERIAL PRIMARY KEY,
);

CREATE TABLE t_batch (
    BatchID SERIAL PRIMARY KEY,
    PurchaseID INT NOT NULL REFERENCES t_purchase(PurchaseID),
    Weight_g INT NOT NULL CHECK (Weight_g > 0)
);

CREATE TABLE t_process_execution(
    Process_executionID SERIAL PRIMARY KEY,
);

CREATE TABLE t_inventory_transaction(
);


