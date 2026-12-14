-- Stammdaten für Meilenstein 1 (Grundlinie: eine Steinart)

INSERT INTO t_component (Name) VALUES
    ('2x4 Stein');

INSERT INTO t_color (Name) VALUES
    ('Rot'), ('Grün'), ('Blau');

INSERT INTO t_component_variant (ComponentID, ColorID)
SELECT c.ComponentID, col.ColorID
FROM t_component c CROSS JOIN t_color col;   -- jede Farbe für jedes Bauteil

INSERT INTO t_warehouse (Name) VALUES
    ('Input-Lager'), ('Trocknungslager'), ('Output-Lager');

INSERT INTO t_process (Name, Sequence_number, Description) VALUES
    ('Waschen',    1, 'Charge aus dem Input-Lager waschen'),
    ('Trocknen',   2, 'Gewaschene Charge im Trocknungslager trocknen'),
    ('Sortieren',  3, 'Charge nach Variante sortieren, Ergebnis ins Output-Lager');

INSERT INTO t_transaction_reason (Name) VALUES
    ('purchase'), ('process_consume'), ('process_output'),
    ('transfer'), ('sale'), ('scrap'), ('correction');
