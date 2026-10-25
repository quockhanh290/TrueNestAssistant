"""Pytest plugin that applies one named in-process mutation."""
from __future__ import annotations
import importlib.util
import os


def load_mutations(path):
    spec = importlib.util.spec_from_file_location("gate_mutations", path)
    if not spec or not spec.loader: raise RuntimeError("cannot load mutation file")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return getattr(mod, "MUTATIONS", {})


def pytest_configure(config):
    name = os.environ.get("GATE_MUTATION", "")
    path = os.environ.get("GATE_MUTATION_FILE", "")
    if not name or not path: return
    mutations = load_mutations(path)
    if name not in mutations: raise RuntimeError(f"unknown mutation: {name}")
    patch, _targets = mutations[name]
    patch()
    config._gate_mutation = name
