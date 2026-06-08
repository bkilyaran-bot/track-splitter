"""
Launcher: patches Flask's duplicate-endpoint assertion, then runs the compiled
bytecode (app.cpython-314.pyc) with __file__ pointing at the project root so
BASE_DIR resolves correctly.

Background: the compiled app has two route handlers both named reanalyze_chords.
Flask raises AssertionError on the second registration; this patch allows
the newer registration to silently overwrite the older one.
"""
import os
import sys
import importlib.util

_here = os.path.dirname(os.path.abspath(__file__))

# ── Patch Flask before the bytecode loads ────────────────────────────────────
from flask import Flask as _Flask

_orig_add_url_rule = _Flask.add_url_rule


def _permissive_add_url_rule(self, rule, endpoint=None, view_func=None, **options):
    try:
        _orig_add_url_rule(self, rule, endpoint, view_func, **options)
    except AssertionError as exc:
        if "overwriting an existing endpoint" in str(exc):
            # Derive endpoint name the same way Flask does
            if endpoint is None and view_func is not None:
                endpoint = view_func.__name__
            # The url_map rule is already registered (Flask adds it before the
            # assertion); just update view_functions to point at the newer func.
            if endpoint is not None:
                self.view_functions[endpoint] = view_func
        else:
            raise


_Flask.add_url_rule = _permissive_add_url_rule

# ── Load the compiled bytecode ───────────────────────────────────────────────
_pyc = os.path.join(_here, "__pycache__", "app.cpython-314.pyc")

spec = importlib.util.spec_from_file_location("__main__", _pyc)
module = importlib.util.module_from_spec(spec)

# Override __file__ so BASE_DIR = Path(__file__).parent resolves to project root
module.__file__ = os.path.join(_here, "app.py")
module.__name__ = "__main__"
sys.modules["__main__"] = module

spec.loader.exec_module(module)
