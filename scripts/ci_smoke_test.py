#!/usr/bin/env python3
"""Simple CI smoke test to import core modules without side-effects.

This script avoids importing modules that start servers or perform heavy
network operations at import-time. It verifies that core modules import
cleanly and that `processing.data_loader.load_data()` returns data.
"""
import os
import sys
from importlib import import_module

# Ensure project root is on sys.path so package imports work when running
# this script from the `scripts/` directory.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

modules = [
    'processing.data_loader',
    'embedding.embedder',
    'generation.generator',
    'agents.agent_router',
    'retrieval.search_engine',
]

errors = []
for m in modules:
    try:
        import_module(m)
        print(f'Imported {m}')
    except Exception as e:
        print(f'Failed importing {m}: {e}')
        errors.append((m, str(e)))

if errors:
    print('\nSome imports failed:')
    for m, e in errors:
        print(f'- {m}: {e}')
    sys.exit(1)

# Quick data loader check (non-network, local file read)
try:
    from processing.data_loader import load_data
    docs = load_data()
    print('Loaded docs count:', len(docs))
except Exception as e:
    print('data loader failed:', e)
    sys.exit(1)

print('CI smoke test passed')
