#!/usr/bin/env python3
"""
Convert an enriched CSV (`places_enriched.csv`) to JSONL (`places_enriched.jsonl`).

Usage:
    python scripts/csv_to_jsonl.py

This script is safe to run repeatedly; it will overwrite the JSONL file.
"""
import os
import pandas as pd
import json
import sys


def convert(csv_path, jsonl_path):
    df = pd.read_csv(csv_path)
    df = df.fillna("").astype(str)
    records = df.to_dict(orient="records")

    with open(jsonl_path, "w", encoding="utf-8") as fh:
        for rec in records:
            json.dump(rec, fh, ensure_ascii=False)
            fh.write("\n")

    print(f"Wrote {len(records)} records to {jsonl_path}")


def main():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
    csv_path = os.path.join(base_dir, 'places_enriched.csv')
    jsonl_path = os.path.join(base_dir, 'places_enriched.jsonl')

    if not os.path.exists(csv_path):
        print(f'CSV file not found: {csv_path}')
        sys.exit(1)

    convert(csv_path, jsonl_path)


if __name__ == '__main__':
    main()
