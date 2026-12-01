"""
Regression: create a new project from an imported mesh/scene file and capture the viewport.

Assets are any files Painter accepts for project creation from mesh (`TYPE_MESH`). Point the
regression assets directory or manifest at the files you want to exercise (e.g. `.fbx`, `.usda`).
"""
import pathlib
import time

import automated_tests
import substance_painter as sp
import _substance_painter.display as _disp
import _substance_painter.resource as _resource

from .common import Metric

_MESH_EXTENSIONS = frozenset(
    ext.lower() for ext in _resource.get_supported_extensions(_resource.TYPE_MESH)
)

_RESOLUTION = 1024


def test_name():
    """Returns test name."""
    return "Viewport from import"


def skip_asset(path: pathlib.Path):
    ext = path.suffix[1:].lower() if path.suffix else ""
    return ext not in _MESH_EXTENSIONS


def run_tests(asset: pathlib.Path, output_path: pathlib.Path):
    """
    Create a new project from the given import file, then save the viewport to a bitmap.
    """
    mesh_path = str(asset.resolve())
    with automated_tests.resources.create_project(mesh_path):
        if not sp.project.is_in_edition_state():
            raise RuntimeError("not in edition state")

        out_path = output_path / f"test_{asset.stem}_viewport.bmp"
        t0 = time.process_time()
        _disp.save_viewport(str(out_path), _RESOLUTION, _RESOLUTION, False)
        viewport_time = time.process_time() - t0

        metrics = [
            Metric(name="viewport_save_time", value=viewport_time, value_unit="s")
        ]

    return metrics
