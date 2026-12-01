"""

"""
import json
import logging
import pathlib
import os

import automated_tests
import substance_painter as sp
import _substance_painter as _sp

from .common import utils


logger = logging.getLogger(__name__)


def test_name():
    """Returns test name."""
    return "Export all layerstack layers, groups, masks and actions"


def skip_asset(path: pathlib.Path):
    return path.suffix.lower() != '.spp'


def test_setup():
    enabled = _sp.feature.is_enabled(_sp.feature.RunTimeFeature.ReuseTextureCache)
    _sp.feature.set_enabled(_sp.feature.RunTimeFeature.ReuseTextureCache, False)
    return enabled


def test_teardown(enabled):
    _sp.feature.set_enabled(_sp.feature.RunTimeFeature.ReuseTextureCache, enabled)


params = {
    "fileFormat": "bmp",
    "bitDepth": "8",
    "dithering": False,
    "paddingAlgorithm": "transparent",
    "dilationDistance": 0,
    "keepAlpha": True,
    "sizeLog2": 9
}
ext = "bmp"


def sanitized_name(node):
    return node.get_name().replace(' ', '').replace('_', '').replace('-', '')


def _export_stack_node_texture(node, channel, file_path, params):
    return sp.export.TextureExportResult(
        *_sp.export.export_stack_node_texture(node.uid(), channel, file_path, json.dumps(params)))


def _export_stack_node_texture_except(node, channel_type, path, params):
    logger.info(
        f'Exporting node {node.get_parent().get_name() if node.get_parent() else ""}/{node.get_name()} ({node.get_type()}, uid:{node.uid()}, channel:{channel_type}, stack{node.get_stack().name()})...'
    )
    result = _export_stack_node_texture(node, channel_type, path, params)
    if result.status != sp.export.ExportStatus.Success:
        raise RuntimeError(result.message)


def _test_export_effects(output_path: pathlib.Path):

    def export_layer_effects(layer):
        assert sanitized_name(layer)
        assert ext

        stack = layer.get_stack()
        for mask_effect in layer.mask_effects():
            assert sanitized_name(mask_effect)
            assert mask_effect.uid()

            path = str(
                output_path /
                f'$textureSet_{sanitized_name(layer)}_MaskEffect_{sanitized_name(mask_effect)}_{mask_effect.uid()}(_$udim).{ext}'
            )
            _export_stack_node_texture_except(mask_effect, None, path, params)

        for channel_type in stack.all_channels():
            channel_str = utils.Asm.ChannelType(channel_type.value).name
            assert channel_str

            for content_effect in layer.content_effects():
                assert sanitized_name(content_effect)
                assert content_effect.uid()

                path = str(
                    output_path /
                    f'$textureSet_{sanitized_name(layer)}_Effect_{sanitized_name(content_effect)}_{content_effect.uid()}_{channel_str}(_$udim).{ext}'
                )
                _export_stack_node_texture_except(content_effect, channel_type, path, params)

    automated_tests.resources.for_all_nodes(export_layer_effects)


def _test_export_nodes(output_path: pathlib.Path):

    def export_layer(layer):
        assert sanitized_name(layer)
        assert layer.uid()
        assert ext

        if isinstance(layer, sp.layerstack.LayerNode) and layer.has_mask():

            path = str(output_path /
                       f'$textureSet_{sanitized_name(layer)}_{layer.uid()}_Mask(_$udim).{ext}')
            _export_stack_node_texture_except(layer, None, path, params)

        stack = layer.get_stack()
        for channel_type in stack.all_channels():
            channel_str = utils.Asm.ChannelType(channel_type.value).name
            assert channel_str

            path = str(
                output_path /
                f'$textureSet_{sanitized_name(layer)}_{layer.uid()}_{channel_str}(_$udim).{ext}')
            _export_stack_node_texture_except(layer, channel_type, path, params)

    automated_tests.resources.for_all_nodes(export_layer)


def run_tests(asset: pathlib.Path, output_path: pathlib.Path):
    with automated_tests.resources.open_project(str(asset)):
        if not sp.project.is_in_edition_state():
            raise RuntimeError("not in edition state")

        try:
            _test_export_nodes(output_path)
            _test_export_effects(output_path)
        except Exception as error:
            logger.error(f"{error}")
