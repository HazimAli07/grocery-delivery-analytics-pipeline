"""Reconcile the public 2017 Instacart tables and export aggregate basket rhythms."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import duckdb

SOURCE = "https://tech.instacart.com/3-million-instacart-orders-open-sourced-d40d29ead6f2"
EXPECTED = {"orders": 3_421_083, "prior": 32_434_489, "train": 1_384_617}


def dictionary(conn, name, path, columns):
    conn.execute(f"CREATE TABLE {name} AS SELECT {columns} FROM read_csv(?, header=true)", [str(path)])


def build(conn, root, prior):
    inputs = {
        "orders": root / "orders.csv", "products": root / "products.csv",
        "departments": root / "departments.csv", "prior": prior, "train": root / "order_products_train.csv",
    }
    dictionary(conn, "orders", inputs["orders"],
               "order_id::INT AS id, user_id::INT AS user_id, eval_set, order_dow::INT AS day, order_hour_of_day::INT AS hour")
    dictionary(conn, "products", inputs["products"], "product_id::INT AS id, department_id::INT AS department")
    dictionary(conn, "departments", inputs["departments"], "department_id::INT AS id, department AS name")
    for name in ("prior", "train"):
        dictionary(conn, name, inputs[name],
                   "order_id::INT AS order_id, product_id::INT AS product_id, add_to_cart_order::INT AS position, reordered::INT AS reordered")
    for name, expected in EXPECTED.items():
        if conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0] != expected:
            raise ValueError(f"Source row reconciliation failed for {name}")
    for name in ("orders", "products", "departments"):
        all_rows, keys = conn.execute(f"SELECT count(*), count(DISTINCT id) FROM {name}").fetchone()
        if all_rows != keys:
            raise ValueError(f"Invalid primary key in {name}")

    conn.execute("""
        CREATE VIEW lines AS
        SELECT 'prior' AS source, * FROM prior
        UNION ALL SELECT 'train' AS source, * FROM train
    """)
    conn.execute("""
        CREATE TABLE baskets (
            order_id INT, size BIGINT, positions BIGINT, first INT,
            last INT, products BIGINT, reorders BIGINT, invalid BIGINT
        )
    """)
    # Bound the distinct-aggregation state while keeping each order in one batch.
    minimum, maximum = conn.execute("SELECT min(order_id), max(order_id) FROM lines").fetchone()
    step = 350_000
    for first in range(minimum, maximum + 1, step):
        conn.execute("""
            INSERT INTO baskets
            SELECT l.order_id, count(*) AS size, count(DISTINCT position), min(position),
                   max(position), count(DISTINCT product_id), sum(reordered),
                   count(*) FILTER (WHERE reordered NOT IN (0,1) OR reordered IS NULL
                              OR product_id IS NULL OR position IS NULL)
            FROM lines l WHERE l.order_id >= ? AND l.order_id < ?
            GROUP BY l.order_id
        """, [first, first + step])
    audit = conn.execute("""
        SELECT count(*) AS baskets, sum(size)::BIGINT AS items, sum(reorders)::BIGINT AS reorders,
               count(*) FILTER (WHERE size <> positions OR size <> products
                                OR first <> 1 OR last <> size OR invalid <> 0) AS invalid_baskets
        FROM baskets
    """).fetchone()
    expected_lines = EXPECTED["prior"] + EXPECTED["train"]
    if audit[1] != expected_lines or audit[3] != 0:
        raise ValueError(f"Cart validation failed: {audit}")
    trips, missing, users = conn.execute("""
        SELECT count(*), count(*) FILTER (WHERE b.order_id IS NULL), count(DISTINCT o.user_id)
        FROM orders o LEFT JOIN baskets b ON o.id = b.order_id
    """).fetchone()
    no_key, misaligned = conn.execute("""
        SELECT count(*) FILTER (WHERE o.id IS NULL OR p.id IS NULL OR d.id IS NULL),
               count(*) FILTER (WHERE o.eval_set <> l.source)
        FROM lines l
        LEFT JOIN orders o ON o.id = l.order_id
        LEFT JOIN products p ON p.id = l.product_id
        LEFT JOIN departments d ON p.department = d.id
    """).fetchone()
    if (no_key, misaligned) != (0, 0):
        raise ValueError(f"Invalid source references: {(no_key, misaligned)}")
    invalid_orders, unmatched_train = conn.execute("""
        SELECT count(*) FILTER (WHERE day NOT BETWEEN 0 AND 6 OR hour NOT BETWEEN 0 AND 23
                               OR day IS NULL OR hour IS NULL OR eval_set IS NULL OR user_id IS NULL),
               count(*) FILTER (WHERE b.order_id IS NULL AND eval_set <> 'test')
        FROM orders o LEFT JOIN baskets b ON o.id = b.order_id
    """).fetchone()
    if invalid_orders or unmatched_train:
        raise ValueError("Order timestamps or item-list coverage failed validation")
    slots = conn.execute("""
        SELECT day, hour, count(*), sum(b.size)::BIGINT, sum(b.reorders)::BIGINT
        FROM baskets b JOIN orders o ON b.order_id = o.id
        GROUP BY day, hour ORDER BY day, hour
    """).fetchall()
    departments = conn.execute("""
        SELECT o.day * 24 + o.hour AS slot, d.id, count(*) AS count, sum(l.reordered)::BIGINT
        FROM lines l JOIN orders o ON o.id = l.order_id
        JOIN products p ON p.id = l.product_id JOIN departments d ON d.id = p.department
        GROUP BY slot, d.id ORDER BY slot, count DESC, d.id
    """).fetchall()
    if len(slots) != 168 or sum(row[2] for row in slots) != audit[0] or sum(row[3] for row in slots) != sum(row[2] for row in departments):
        raise ValueError("Published summary totals do not reconcile")
    ingested = {}
    for name, path in inputs.items():
        with path.open("rb") as stream:
            ingested[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "source": SOURCE, "orders": trips, "users": users, "baskets": audit[0], "items": audit[1],
        "reorders": audit[2], "ordersWithoutItems": missing, "invalidBaskets": audit[3],
        "sourceCounts": EXPECTED, "sha256": ingested, "cells": slots,
        "departments": dict(conn.execute("SELECT id, name FROM departments").fetchall()),
        "departmentSlots": departments,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_folder", type=Path)
    parser.add_argument("prior_csv", type=Path)
    parser.add_argument("--output", type=Path, default=Path("docs/basket/evidence.json"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="basket-clock-") as tmp, duckdb.connect(
        str(Path(tmp) / "cart.duckdb"), config={"threads": 4, "memory_limit": "4GB", "preserve_insertion_order": False}
    ) as conn:
        report = build(conn, args.core_folder, args.prior_csv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, separators=(",", ":")) + "\n", encoding="utf-8")
    print({key: report[key] for key in ("orders", "users", "baskets", "items", "reorders", "ordersWithoutItems")})


if __name__ == "__main__":
    main()
