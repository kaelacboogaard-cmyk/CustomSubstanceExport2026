"""

"""
import contextlib
import json
import logging
import os
import pathlib
import statistics
import time

import automated_tests
import substance_painter as sp
import _substance_painter.display as _disp

from .common import Metric, test_id

logger = logging.getLogger(__name__)


def test_name():
    """Returns test name."""
    return "Compares viewport render from document texture cache VS fresh engine render"


def skip_asset(path: pathlib.Path):
    return path.suffix.lower() != '.spp'


def _hide_all_nodes(dict_visible):

    def _hide_layer(layer):
        dict_visible[layer] = layer.is_visible()
        layer.set_visible(False)

    automated_tests.resources.for_all_nodes(_hide_layer)


def _reset_visibility(dict_visible):

    def _reset_layer_visibility(layer):
        layer.set_visible(dict_visible[layer])

    automated_tests.resources.for_all_nodes(_reset_layer_visibility)


@contextlib.contextmanager
def _all_nodes_hidden():
    """Hide all nodes, reset visibility at exit"""
    dict_visible = dict()
    _hide_all_nodes(dict_visible)
    try:
        yield
    finally:
        _reset_visibility(dict_visible)


def run_tests(asset: pathlib.Path, output_path: pathlib.Path):
    """
    Saves viewport result right after opening a project (ie using the document texture cache),
    then the viewport result of an engine recomputation
    If they are different, it saves a diff as well.
    The test does not fail if the two images are different,
    as document texture cache could be outdated on older projects
    We just save the outputs for regression detection, and possibly manual review
    """
    with automated_tests.resources.open_project(str(asset)):
        if not sp.project.is_in_edition_state():
            raise RuntimeError("not in edition state")

        t = time.process_time()
        out_path_document = output_path / f'test_{asset.stem}_cache.bmp'
        out_path_engine = output_path / f'test_{asset.stem}_engine.bmp'

        resolution = 512
        _disp.save_viewport(str(out_path_document), resolution, resolution, False)

        # force engine recomputation from scratch :
        # hide all layers, trigger engine update,
        # then show the layers again and trigger the engine update again
        with _all_nodes_hidden():
            # dummy save to force engine update without any visible layer
            _disp.save_viewport(str(out_path_engine), resolution, resolution, False)
            os.remove(out_path_engine)

        _disp.fetch_engine_duration()  # reset engine duration
        _disp.save_viewport(str(out_path_engine), resolution, resolution, False)
        engine_duration = _disp.fetch_engine_duration()

        time_no_io = time.process_time() - t

        metrics = [
            Metric(name="time_no_io", value=time_no_io, value_unit='s'),
            Metric(name="engine_duration", value=engine_duration, value_unit='ms')
        ]

    return metrics
