"""
Engine tests module
"""
from __future__ import annotations

import importlib
import inspect
import logging
import os

logger = logging.getLogger(__name__)


def get_all_tests():
    """Get all tests."""
    for (_, _, filenames) in os.walk(os.path.dirname(__file__)):
        filenames = [
            filename for filename in filenames
            if filename.startswith('test_') and filename.endswith('.py')
        ]
        modules = [
            importlib.import_module(".".join([__name__, filename[:-3]]))
            for filename in sorted(filenames)
        ]
        return [mod for mod in modules if inspect.isfunction(mod.run_tests)]
