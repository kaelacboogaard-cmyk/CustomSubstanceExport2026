"""

"""
import logging
import os
import pathlib
import shutil

import automated_tests
import substance_painter as sp
import _substance_painter as _sp

from .common import utils

logger = logging.getLogger(__name__)


def _maps_from_channel(channel):
    channel_name = channel.type().name
    src_map_type = channel_name.lower()

    if channel.is_color():
        return [{
            'destChannel': 'R',
            'srcChannel': 'R',
            'srcMapName': src_map_type,
            'srcMapType': 'documentMap',
            'srcPath': ''
        }, {
            'destChannel': 'G',
            'srcChannel': 'G',
            'srcMapName': src_map_type,
            'srcMapType': 'documentMap',
            'srcPath': ''
        }, {
            'destChannel': 'B',
            'srcChannel': 'B',
            'srcMapName': src_map_type,
            'srcMapType': 'documentMap',
            'srcPath': ''
        }]
    else:
        return [{
            'destChannel': 'L',
            'srcChannel': 'L',
            'srcMapName': src_map_type,
            'srcMapType': 'documentMap',
            'srcPath': ''
        }]


def test_name():
    """Returns test name."""
    return "Export all texture sets / all channels"


def skip_asset(path: pathlib.Path):
    """Returns whether the path is a supported asset path."""
    return path.suffix.lower() != '.spp'


def test_setup():
    enabled = _sp.feature.is_enabled(_sp.feature.RunTimeFeature.ReuseTextureCache)
    _sp.feature.set_enabled(_sp.feature.RunTimeFeature.ReuseTextureCache, False)
    return enabled


def test_teardown(enabled):
    _sp.feature.set_enabled(_sp.feature.RunTimeFeature.ReuseTextureCache, enabled)


def run_tests(asset: pathlib.Path, output_path: pathlib.Path):
    """
    """
    with automated_tests.resources.open_project(str(asset)):
        if not sp.project.is_in_edition_state():
            raise RuntimeError("not in edition state")

        for ts in sp.textureset.all_texture_sets():
            material_layering = False
            try:
                ts.get_stack()
            except ValueError:  # material layering projects do not have a stack
                material_layering = True
            for stack in ts.all_stacks():

                def filename(channel):
                    # TODO: add resolution
                    channeltype = utils.Asm.ChannelType(channel.type().value)
                    return f'$mesh_$textureSet_{channeltype.name}'

                channels = stack.all_channels()
                maps = [{
                    'channels': _maps_from_channel(ch),
                    'fileName': filename(ch),
                    'parameters': {
                        'fileFormat': 'bmp',
                        'bitDepth': '8',
                        'dithering': False
                    }
                } for _, ch in channels.items()]

                preset = {"name": "TestExportPaddingDilation", "maps": maps}

                rootPath = f'{ts.name}/{stack.name()}' if material_layering else f'{ts.name}'
                config = {
                    "exportPath": str(output_path),
                    "exportShaderParams": False,
                    "defaultExportPreset": preset["name"],
                    "exportPresets": [preset],
                    "exportList": [{
                        "rootPath": rootPath,
                        "filter": {
                            "outputMaps": [map["fileName"] for map in maps]
                        }
                    }],
                    "exportParameters": [{
                        "parameters": {
                            "fileFormat": "bmp",
                            "bitDepth": "8",
                            "dithering": False,
                            "paddingAlgorithm": "transparent",
                            "dilationDistance": 0,
                        }
                    }]
                }

                try:
                    msg = f"exporting texture set \"{rootPath}\""
                    result = sp.export.export_project_textures(config)
                    if result.status != sp.export.ExportStatus.Success:
                        raise RuntimeError(result.message)
                    logger.info(f"{msg}... Ok")
                except Exception as error:
                    logger.error(f"{msg}... \n{error}")
