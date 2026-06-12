#!/usr/bin/env python3
"""
Convert `places_enriched.jsonl` or `places_enriched.csv` into a SQLite database
`places_enriched.db` with a single table `places`.

Usage:
    python scripts/jsonl_to_sqlite.py

This is idempotent and will replace the `places` table each run.
"""
import os
import sys
import sqlite3
import pandas as pd


def main():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
    jsonl_path = os.path.join(base_dir, 'places_enriched.jsonl')
    csv_path = os.path.join(base_dir, 'places_enriched.csv')
    db_path = os.path.join(base_dir, 'places_enriched.db')

    if os.path.exists(jsonl_path):
        df = pd.read_json(jsonl_path, lines=True)
    elif os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        print('No JSONL or CSV source found in data/; run scripts/csv_to_jsonl.py first')
        sys.exit(1)

    df = df.fillna("").astype(str)

    try:
        conn = sqlite3.connect(db_path)
        df.to_sql('places', conn, if_exists='replace', index=False)
        conn.close()
        print(f'Wrote {len(df)} rows to {db_path} (table: places)')
    except Exception as e:
        print('Failed to write SQLite DB:', e)
        sys.exit(1)


if __name__ == '__main__':
    main()
