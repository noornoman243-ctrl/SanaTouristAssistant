#!/usr/bin/env python3
"""
Local search utility that loads `places_enriched.jsonl` and performs simple
text matching over `Name`, `Description`, `Location`, and `ComparisonNotes`.

If `vectors.npy` and `faiss.index` exist it will also perform embedding-based
nearest-neighbor search using existing embeddings. This tool is useful for
quick validation and manual inspection.

Usage:
    python scripts/search_local.py "your query"
"""
import os
import sys
import json
from pathlib import Path
from collections import defaultdict

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / 'data'


def load_jsonl(path):
    items = []
    if not path.exists():
        return items
    with open(path, 'r', encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                items.append(json.loads(line))
    return items


def simple_search(items, query, top_n=5):
    q = query.lower()
    scores = []
    for i, it in enumerate(items):
        text = ' '.join([
            it.get('Name',''),
            it.get('Description',''),
            it.get('Location',''),
            it.get('ComparisonNotes','')
        ]).lower()
        score = text.count(q)
        if score > 0:
            scores.append((score, i))

    scores.sort(reverse=True)
    results = [items[i] for _, i in scores[:top_n]]
    return results


def print_result(it):
    print('---')
    for k in ['Category','Type','Name','Location','Address','Price','Currency','Price_Range','Rating','ReviewsCount','Quality','Contact','Phone','Email','Website','OpeningHours','Facilities','ComparisonNotes','Description']:
        if k in it and it[k]:
            print(f"{k}: {it[k]}")


def main():
    if len(sys.argv) < 2:
        print('Usage: python scripts/search_local.py "query"')
        sys.exit(1)

    query = sys.argv[1]

    jsonl_path = DATA_DIR / 'places_enriched.jsonl'
    items = load_jsonl(jsonl_path)

    if not items:
        print('No data loaded; run scripts/csv_to_jsonl.py first')
        sys.exit(1)

    results = simple_search(items, query)

    if not results:
        print('No matches found (simple search).')
        sys.exit(0)

    for r in results:
        print_result(r)


if __name__ == '__main__':
    main()
