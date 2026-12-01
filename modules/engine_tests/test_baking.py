"""
Generic test scenario for bakers. Can accept a json file that configure more precisely
how to create the project and launch the bakers.
"""

import logging
import json
import pathlib
import time
import functools

import substance_painter as sp
import substance_painter.project as project
import _substance_painter.resource as _resource

from .common import Metric, test_id
import engine_tests.common.baking_scenario as bkscenario
import automated_tests

from PySide6 import QtCore

logger = logging.getLogger(__name__)
mesh_supported_extensions = _resource.get_supported_extensions(_resource.TYPE_MESH)

def test_name():
    """Returns test name."""
    return "Baking"


def skip_asset(path: pathlib.Path):
    assert path.is_file()
    return not path.name.endswith(bkscenario.PARAM_FILE_ENDING)

def _setup_baking_params(user_params: dict, mesh_high: list, mesh_cage: str, resource_folder: pathlib.Path):
    if user_params:
        bkscenario.apply_baking_parameters(user_params, resource_folder)
    else:
        all_bakers = [v[0] for _, v in sp.textureset.MeshMapUsage.__entries.items()]
        for ts in sp.textureset.all_texture_sets():
            param = sp.baking.BakingParameters.from_texture_set(ts)
            param.set_textureset_enabled(True)
            param.set_enabled_bakers(all_bakers)
        commons = param.common()

        # legacy behavior, if no scenario then just load available high poly and cage
        param_override = {}
        if mesh_high:
            param_override[commons['HipolyMesh']] = '|'.join(mesh_high)
        param_override[commons['LowAsHigh']] = bool(mesh_high is None)
        if mesh_cage:
            param_override[commons['CageMode']] = 2
            param_override[commons['CageMesh']] = mesh_cage
        param.set(param_override)


def _bake():
    t = time.process_time()

    for ts in sp.textureset.all_texture_sets():
        if not sp.baking.BakingParameters.from_texture_set(ts).is_textureset_enabled():
            continue
        automated_tests.resources.fiber_execute_and_wait_for_events(
            functools.partial(sp.baking.bake_async, ts), [sp.event.BakingProcessEnded], 1000)

    elapsed_time = time.process_time() - t

    return elapsed_time


def _export_mesh_maps(scenario_name, output_path):

    def convert_to_grayscale_when_possible(channels: list[dict]):
        mapping = {}
        for channel in channels:
            if channel['srcChannel'] not in mapping:
                mapping[channel['srcChannel']] = set()
            mapping[channel['srcChannel']].add(channel['destChannel'])

        if len(mapping.keys()) == 1 and 'L' in mapping.keys() and mapping['L'] == set(
            {'R', 'G', 'B'}):
            channel = channels[0]
            channel['srcChannel'] = 'L'
            channel['destChannel'] = 'L'
            return [channel]
        else:
            return channels

    resource_presets = sp.export.list_resource_export_presets()

    preset = None
    preset_name = "Mesh Maps"
    for resource_preset in resource_presets:
        if resource_preset.resource_id.name == preset_name:
            preset = resource_preset
            break

    if preset is None:
        raise RuntimeError("Preset '%s' not found")

    start_time = time.process_time()
    maps = preset.list_output_maps()
    if scenario_name:
        for m in maps:
            m['fileName'] = f'{scenario_name}{m["fileName"]}'

    for m in maps:
        m['channels'] = convert_to_grayscale_when_possible(m['channels'])

    # Create a new preset
    new_preset_name = "Mesh Maps test"
    new_preset = {"name": new_preset_name, "maps": maps}

    def is_map_set(txset, map):
        exportname_to_usage_map = {
            "normal_base": sp.textureset.MeshMapUsage.Normal,
            "world_space_normals": sp.textureset.MeshMapUsage.WorldSpaceNormal,
            "id": sp.textureset.MeshMapUsage.ID,
            "position": sp.textureset.MeshMapUsage.Position,
            "bent_normals": sp.textureset.MeshMapUsage.BentNormals,
            "ambient_occlusion": sp.textureset.MeshMapUsage.AO,
            "curvature": sp.textureset.MeshMapUsage.Curvature,
            "thickness": sp.textureset.MeshMapUsage.Thickness,
            "height": sp.textureset.MeshMapUsage.Height,
            "opacity": sp.textureset.MeshMapUsage.Opacity
        }
        usage = exportname_to_usage_map[map['channels'][0]['srcMapName']]
        return txset.get_mesh_map_resource(usage) is not None

    for ts in sp.textureset.all_texture_sets():
        msg = f"exporting baked mesh maps of texture set \"{ts.name}\""
        try:
            export_config = {
                "exportShaderParams":
                False,
                "exportPath":
                str(output_path),
                "defaultExportPreset":
                new_preset_name,
                "exportPresets": [new_preset],
                "exportList": [{
                    "rootPath": ts.name,
                    "filter": {
                        "outputMaps": [map["fileName"] for map in maps if is_map_set(ts, map)]
                    }
                }],
                "exportParameters": [{
                    "parameters": {
                        "fileFormat": "bmp",
                        "bitDepth": "8",
                        "dithering": False,
                        "paddingAlgorithm": "passthrough",
                    }
                }]
            }

            result = sp.export.export_project_textures(export_config)
            if result.status != sp.export.ExportStatus.Success:
                raise RuntimeError(result.message)
            logger.info("%s ... Ok", msg)
        except Exception as error:
            logger.error("%s... Error\n'%s'", msg, error)

    elapsed_time = time.process_time() - start_time
    return elapsed_time


def _rchop(s: str, suffix: str):
    if suffix and s.endswith(suffix):
        return s[:-len(suffix)]
    return s


def run_tests(asset: pathlib.Path, output_path: pathlib.Path):
    """
    Test baking
    """
    settings = project.Settings(default_texture_resolution=512,
                                normal_map_format=sp.project.NormalMapFormat.OpenGL,
                                tangent_space_mode=sp.project.TangentSpace.PerVertex,
                                project_workflow=sp.project.ProjectWorkflow.UVTile)

    mesh_low = None
    user_params = None
    with open(asset, "r", encoding="utf-8") as f:
        user_params = json.load(f)
        if "normal_map_format" in user_params:
            settings.normal_map_format = sp.project.NormalMapFormat(
                user_params["normal_map_format"])
        if "tangent_space_mode" in user_params:
            settings.tangent_space_mode = sp.project.TangentSpace(
                user_params["tangent_space_mode"])
        if "project_workflow" in user_params:
            settings.project_workflow = sp.project.ProjectWorkflow(
                user_params["project_workflow"])
        if "mesh" in user_params:
            mesh_low = asset.parent.joinpath(user_params["mesh"])
        else:
            for file in asset.parent.glob("*_low.*"):
                if file.suffix[1:].lower() in mesh_supported_extensions:
                    mesh_low = file
                    break
    assert user_params
    if (not mesh_low or not mesh_low.exists()):
        raise RuntimeError(f"Could not find a low poly for scenario {asset} (tested: {mesh_low})")
    mesh_low.resolve()

    with automated_tests.resources.create_project(str(mesh_low), settings):
        if not sp.project.is_in_edition_state():
            raise RuntimeError("not in edition state")

        mesh_high = []
        mesh_cage = None
        for file_path in asset.parent.glob("*.*"):
            if file_path.suffix[1:].lower() in mesh_supported_extensions:
                if file_path.match("*_high.*"):
                    mesh_high.append(QtCore.QUrl.fromLocalFile(file_path.resolve()).toString())
                elif file_path.match("cage.*") and mesh_cage is None:
                    mesh_cage = QtCore.QUrl.fromLocalFile(file_path.resolve()).toString()

        _setup_baking_params(user_params, mesh_high, mesh_cage, asset.parent)

        baking_duration = _bake()
        export_duration = _export_mesh_maps(
            None if user_params is None else _rchop(asset.name, bkscenario.PARAM_FILE_ENDING),
            output_path)

        metrics = [
            Metric(name="baking_duration", value=baking_duration, value_unit='s'),
            Metric(name="export_duration", value=export_duration, value_unit='s'),
        ]

    return metrics
