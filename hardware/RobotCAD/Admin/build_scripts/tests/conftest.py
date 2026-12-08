import os
import sys

import pytest

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)


def pytest_configure(config):
    config.addinivalue_line("markers", "sw: needs a real SolidWorks install (run with -m sw)")


def pytest_collection_modifyitems(config, items):
    if "sw" in (config.getoption("-m") or ""):
        return
    skip = pytest.mark.skip(reason="SolidWorks test; run with -m sw")
    for item in items:
        if "sw" in item.keywords:
            item.add_marker(skip)
