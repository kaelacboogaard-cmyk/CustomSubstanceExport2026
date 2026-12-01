##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2020 Adobe
# All Rights Reserved.
#
# NOTICE:  All information contained herein is, and remains
# the property of Adobe and its suppliers, if any. The intellectual
# and technical concepts contained herein are proprietary to Adobe
# and its suppliers and are protected by all applicable intellectual
# property laws, including trade secret and copyright laws.
# Dissemination of this information or reproduction of this material
# is strictly forbidden unless prior written permission is obtained
# from Adobe.
##########################################################################

"""
Painter test automation resources.

Keep resources here as small as possible.
"""

import contextlib
from typing import Callable, Dict, List, Type
import os
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace

import substance_painter.event
import substance_painter.project
import _substance_painter.fiber


_state = SimpleNamespace(tmp_resources_dir=None)


def setup_resources():
    """Create resources that need to be spawned at runtime (e.g. non-ascii named files)."""
    if _state.tmp_resources_dir is not None:
        raise Exception("Resources already set up.")
    _state.tmp_resources_dir = tempfile.mkdtemp(prefix="tmp_resources_")
    shutil.copy(get_resource_path("test_c2pa.png"), test_signedimage_path())


def teardown_resources():
    """Remove resources created by `setup_resources`."""
    if _state.tmp_resources_dir is None:
        raise Exception("Resources were not set up.")
    shutil.rmtree(_state.tmp_resources_dir, ignore_errors=True)
    _state.tmp_resources_dir = None


def copy_update(src: Path, dst: Path):
    """
    Copy a file and ensure the destination file has a greater mtime than the source file.
    Useful to ensure the file is considered as modified by Painter when doing automatic testing.
    """
    v0_lstat = dst.lstat() if dst.exists() else None
    shutil.copy(src, dst)
    if v0_lstat:
        # Add 1 second to mtime to ensure the file is considered as modified
        os.utime(dst, ns=(v0_lstat.st_atime_ns, v0_lstat.st_mtime_ns + 1000000000))


def copy_update_list(src: List[Path], dst: List[Path]):
    assert len(src) == len(dst)
    for i in range(len(src)):
        copy_update(src[i], dst[i])


def get_resource_path(resource_name):
    """Returns the path to a resource contained in the resources module."""
    return os.path.join(os.path.dirname(__file__), resource_name)


def test_image_path():
    """Returns a path to an image file."""
    return get_resource_path("test_image.png")


def test_signedimage_path():
    """Returns a path to a signed image file."""
    return os.path.join(_state.tmp_resources_dir, "test_c2pa-nonascii👈.png")


def test_signedvectorial_path():
    """Returns a path to a signed vector graphics file."""
    return get_resource_path("test_c2pa.svg")


def test_image_32f_path():
    """Returns a path to an image file with 32 floating point data"""
    return get_resource_path("32f.exr")


def svg_shapes_path():
    """Returns a path to shapes.svg."""
    return get_resource_path("shapes.svg")


def ai_shapes_path():
    """Returns a path to shapes.ai."""
    return get_resource_path("shapes.ai")


def test_substance_path():
    """Returns the path to Autumn_Leaves.sbsar."""
    return get_resource_path("Autumn_Leaves.sbsar")


def pbr_material_standard():
    """Returns the path to pbr_material_standard.sbsar."""
    return get_resource_path("PbrMaterialStandard.sbsar")


def pbr_material_without_height():
    """Returns the path to pbr_material_without_height.sbsar."""
    return get_resource_path("PbrMaterialWithoutHeight.sbsar")


def generator_single_output():
    """Returns the path to generatorsingleoutput.sbsar."""
    return get_resource_path("GeneratorSingleOutput.sbsar")


def generator_two_outputs():
    """Returns the path to generatortwooutputs.sbsar."""
    return get_resource_path("GeneratorTwoOutputs.sbsar")


def generator_disabled_output():
    """Returns the path to generatorWithDisabledOutput.sbsar."""
    return get_resource_path("GeneratorWithDisabledOutput.sbsar")


def substance_input_test():
    """Returns the path to substance_input_test.sbsar."""
    basename = "substance_input_test"
    return (basename, get_resource_path(f'{basename}.sbsar'))


def filter_single_output():
    """Returns the path to filtersingleoutput."""
    return get_resource_path("FilterSingleOutput.sbsar")


def filter_multi_outputs():
    """Returns the path to filtermultioutputs."""
    return get_resource_path("FilterMultiOutputs.sbsar")


def filter_disabled_output():
    """Returns the path to filterwithdisabledoutput."""
    return get_resource_path("FilterWithDisabledOutput.sbsar")


def filter_invalid():
    """Returns the path to filterinvalid."""
    return get_resource_path("FilterInvalid.sbsar")


def preset_metal_polished_material_mode():
    """Returns the path to metal_polished_material_mode.sppr."""
    return get_resource_path("metal_polished_material_mode.sppr")


def preset_metal_brushed_basecolor_only():
    """Returns the path to metal_brushed_basecolor_only.sppr."""
    return get_resource_path("metal_brushed_basecolor_only.sppr")


def test_uv_tile_mesh_path():
    """Returns a path to an asset using udims."""
    return get_resource_path("4udims.obj")


def test_3_uv_tile_4_meshes_path():
    """Returns a path to an asset with 4 meshes across 3 udims."""
    return get_resource_path("4cubes3udims.fbx")


def test_5_uv_sets_mesh_path():
    """Returns a path to an asset with 5 uv sets."""
    return get_resource_path("cube5uvsets.fbx")


def test_1_ts_mesh_path():
    """
    Returns a path to an asset with 1 texture set (MatCube1)

    Can be used in combination with the mesh below to write tests with
    Enabled/Disabled TextureSets.
    """
    return get_resource_path("cubes_1_ts.fbx")


def test_2_ts_mesh_path():
    """
    Returns a path to an asset with 2 texture sets (MatCube1, MatCub2)

    Can be used in combination with the mesh above to write tests with
    Enabled/Disabled TextureSets.
    """
    return get_resource_path("cubes_2_ts.fbx")


def test_3_uv_tiles_4_ts_mesh_path():
    """
    Returns a path to an asset with 3 UDIMS and 4 texture sets (Cube01, Cube02, Cube03, Cube04)
    """
    return get_resource_path("4Cubes4TS3Udims.fbx")


def test_font_path():
    """Returns a path to """
    return get_resource_path("Unitblock.ttf")


def material_with_presets():
    """Returns a path to a substance material that has multiple presets."""
    return get_resource_path("MaterialMultiplePreset.sbsar")


def substance_colormanagement_test():
    """Returns the path to test_substance_color.sbsar."""
    return get_resource_path('test_substance_color.sbsar')


def substance_ocio_config():
    """Returns the path to test_substance_color.sbsar."""
    return get_resource_path('substance/config.ocio')


def project_future_binary_data():
    """Returns the path to a too recent file project that can't be opened by painter"""
    return get_resource_path('future_binary_data.spp')


def cube_normal_map_mesh():
    """Returns the path to cube_normal_map.glb."""
    return get_resource_path('cube_normal_map.glb')


def auto_update_resources_path():
    """Returns the path to the resources used for the auto update test."""
    return get_resource_path('auto_update')


def fiber_execute_and_wait_for_events(
        x: Callable, events_cls: List[Type],
        timeout: float) -> Dict[Type, List[substance_painter.event.Event]]:
    """
    Execute the given function, then wait for all given event types to be triggered at least once.
    Must be called from a fiber, otherwise the whole application will be suspended (forever...).
    May collect more than one event per event types before resuming the fiber.
    """
    promise = _substance_painter.fiber.Promise()
    future = promise.get_future()

    all_events = {event_cls: [] for event_cls in events_cls}

    def on_event(event):
        all_events[type(event)].append(event)
        if (all(len(all_events[event_cls]) > 0 for event_cls in events_cls)):
            try:
                promise.set_value(None)
            except _substance_painter.fiber.FutureError:
                pass

    for event_cls in events_cls:
        substance_painter.event.DISPATCHER.connect(event_cls, on_event)

    x()

    if not future.wait_for(timeout):
        raise RuntimeError("Time's up!")
    return all_events


def fiber_execute_and_wait_for_event(
        x: Callable, event_cls: Type,
        timeout: float) -> Dict[Type, List[substance_painter.event.Event]]:
    """
    Execute the given function, then wait for the given event type to be triggered.
    Must be called from a fiber, otherwise the whole application will be suspended (forever...).
    May collect more than one event before resuming the fiber.
    """
    return fiber_execute_and_wait_for_events(x, [event_cls], timeout)[event_cls]


def fiber_wait_for_event(event_cls: Type,
                         timeout: float) -> Dict[Type, List[substance_painter.event.Event]]:
    """
    Wait for the given event type to be triggered.
    Must be called from a fiber, otherwise the whole application will be suspended (forever...).
    May collect more than one event before resuming the fiber.
    """
    return fiber_execute_and_wait_for_events(lambda: None, [event_cls], timeout)


@contextlib.contextmanager
def wait_project_ready():
    """
    Context manager that waits for project to be ready and closes the project.
    Must be called from a fiber, otherwise the whole application will be suspended,
    waiting for the project to load (forever...).
    """
    try:
        if not substance_painter.project.is_in_edition_state():
            fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 30.0)
        yield
    finally:
        # Must launch the close project from the main fiber because it manually
        # pump the event loop waiting for previews to complete. It's a mess if
        # this happens from a fiber and can leads to application crash.
        _substance_painter.fiber.run_from_main(substance_painter.project.close)


@contextlib.contextmanager
def new_default_project():
    """
    Context manager that create/close a new default project.
    Must be called from a fiber, otherwise the whole application will be suspended,
    waiting for the project to load (forever...).
    """
    _substance_painter.project.create_default_project()
    with wait_project_ready():
        yield


@contextlib.contextmanager
def new_uv_tiles_project():
    """
    Context manager that create/close a new uv tile test project.
    Must be called from a fiber, otherwise the whole application will be suspended,
    waiting for the project to load (forever...).
    """
    project_settings = substance_painter.project.Settings(
        project_workflow=substance_painter.project.ProjectWorkflow.UVTile)
    substance_painter.project.create(mesh_file_path=test_uv_tile_mesh_path(),
                                     settings=project_settings)
    with wait_project_ready():
        yield


@contextlib.contextmanager
def new_uv_tiles_multiple_meshes_project():
    """
    Context manager that create/close a new uv tile test project with several meshes.
    Must be called from a fiber, otherwise the whole application will be suspended,
    waiting for the project to load (forever...).
    """
    project_settings = substance_painter.project.Settings(
        project_workflow=substance_painter.project.ProjectWorkflow.UVTile)
    substance_painter.project.create(mesh_file_path=test_3_uv_tile_4_meshes_path(),
                                     settings=project_settings)
    with wait_project_ready():
        yield


@contextlib.contextmanager
def open_project(project_name):
    """
    Context manager that create/close a project contained as a resource.
    Must be called from a fiber, otherwise the whole application will be suspended,
    waiting for the project to load (forever...).
    """
    substance_painter.project.open(get_resource_path(project_name))
    with wait_project_ready():
        yield


@contextlib.contextmanager
def create_project(mesh_file_path, settings=substance_painter.project.Settings()):
    """
    Context manager that create/close a project from a mesh file contained as a resource.
    Must be called from a fiber, otherwise the whole application will be suspended,
    waiting for the project to load (forever...).
    """
    substance_painter.project.create(mesh_file_path=mesh_file_path, settings=settings)
    with wait_project_ready():
        yield


def reload_mesh(mesh_file_path, settings):
    timeout = 30.0
    promise = _substance_painter.fiber.Promise()
    future = promise.get_future()

    substance_painter.project.reload_mesh(
        mesh_file_path,
        settings,
        lambda status: promise.set_value(status))

    if not future.wait_for(timeout):
        raise RuntimeError(f"{timeout} seconds timeout exceeded when reloading mesh")

    return future.get()


def _recursive_for_all_nodes(layer, fun):
    fun(layer)
    if type(layer) is substance_painter.layerstack.GroupLayerNode:
        for child in layer.sub_layers():
            _recursive_for_all_nodes(child, fun)


def for_all_nodes(fun):
    """
    Apply function `fun` to all the nodes of all the texture sets of the project.
    `fun` must take a node as argument
    """
    for texture_set in substance_painter.textureset.all_texture_sets():
        for stack in texture_set.all_stacks():
            stack_root_nodes = substance_painter.layerstack.get_root_layer_nodes(stack)
            for layer in stack_root_nodes:
                _recursive_for_all_nodes(layer, fun)
