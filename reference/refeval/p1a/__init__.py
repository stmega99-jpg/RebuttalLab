"""Frozen copy of the P1a reference evaluator (commit ba88e28), kept byte for byte except for this package marker.

It is the legacy path for inputs of schema refeval-input/1: they can be viewed and migrated, never submitted
(refeval.legacy). Nothing in the v2 evaluator imports it except refeval.legacy. Do not edit: the digests are recorded in
tests/legacy/MANIFEST.json and checked by tests/legacy/test_legacy.py.
"""
