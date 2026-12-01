##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2023 Adobe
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

"""Test layersack fill parameters."""

import unittest

import _substance_painter

from . import resources, utilities
from substance_painter import event, layerstack, levels, project, resource, source, textureset
from substance_painter.colormanagement import Color


class TestLayerStackFillSources(unittest.TestCase, utilities.ComparisonUtils):
    """Test layersack fill sources."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

        resource.import_session_resource(resources.pbr_material_standard(),
                                         resource.Usage.BASE_MATERIAL)
        cls.pbr_material_standard = resource.search("PbrMaterialStandard")[0].identifier()

        resource.import_session_resource(resources.pbr_material_without_height(),
                                         resource.Usage.BASE_MATERIAL)
        cls.pbr_material_without_height = resource.search(
            "PbrMaterialWithoutHeight")[0].identifier()

        cls.svg_shapes = resource.import_session_resource(resources.svg_shapes_path(),
                                                          resource.Usage.TEXTURE).identifier()

        cls.font = resource.import_session_resource(resources.test_font_path(),
                                                    resource.Usage.FONT).identifier()

        cls.preset_metal_polished_material_mode = resource.import_session_resource(
            resources.preset_metal_polished_material_mode(),
            resource.Usage.BASE_MATERIAL).identifier()

        cls.preset_metal_brushed_basecolor_only = resource.import_session_resource(
            resources.preset_metal_brushed_basecolor_only(),
            resource.Usage.BASE_MATERIAL).identifier()

        stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.White)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_source_editor_mixin_in_mask(self):
        """Test fill source interface in mask."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, fill.set_source, None, res)

        res = self.pbr_material_standard
        src = fill.set_source(None, self.pbr_material_standard)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(fill.get_source(), src)

        self.assertEqual(fill.source_mode, None)

        with self.assertRaises(ValueError):
            fill.active_channels
        with self.assertRaises(ValueError):
            fill.active_channels = {textureset.ChannelType.BaseColor}

        self.assertRaises(ValueError, fill.get_source, textureset.ChannelType.BaseColor)
        self.assertRaises(ValueError, fill.set_source, textureset.ChannelType.BaseColor, res)
        self.assertRaises(ValueError, fill.reset_source, textureset.ChannelType.BaseColor)

        self.assertRaises(ValueError, fill.get_material_source)
        self.assertRaises(ValueError, fill.set_material_source, res)

        fill.reset_source()
        self.assertIsInstance(fill.get_source(), source.SourceUniformColor)

    def _test_source_editor_mixin_in_split_mode(self, fill):
        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, fill.set_source, textureset.ChannelType.BaseColor, res)

        res = self.pbr_material_standard
        channel = textureset.ChannelType.BaseColor
        other_channel = textureset.ChannelType.Metallic
        src = fill.set_source(channel, res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(fill.get_source(channel), src)
        self.assertEqual(fill.get_source(other_channel), None)

        self.assertEqual(fill.source_mode, source.SourceMode.Split)

        self.assertEqual(fill.active_channels, {channel})
        fill.active_channels = {other_channel}
        self.assertEqual(fill.active_channels, {other_channel})

        self.assertRaises(ValueError, fill.get_source)
        self.assertRaises(ValueError, fill.set_source, None, res)
        self.assertRaises(ValueError, fill.reset_source)

        self.assertRaises(RuntimeError, fill.get_material_source)

        fill.reset_source(other_channel)
        self.assertIsInstance(fill.get_source(other_channel), source.SourceUniformColor)

    def test_source_editor_mixin_in_split_mode(self):
        """Test fill source interface in split mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_source_editor_mixin_in_split_mode(fill)

    def test_filllayer_source_editor_mixin_in_split_mode(self):
        """Test filllayer source interface in split mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_source_editor_mixin_in_split_mode(fill)

    def _test_source_editor_mixin_in_material_mode(self, fill):
        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, fill.set_material_source, res)

        res = self.pbr_material_standard
        src = fill.set_material_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(fill.get_material_source(), src)

        self.assertEqual(fill.source_mode, source.SourceMode.Material)

        default_active_channels = {
            textureset.ChannelType.BaseColor,
            textureset.ChannelType.Metallic,
            textureset.ChannelType.Roughness,
            textureset.ChannelType.Normal,
            textureset.ChannelType.Height,
        }
        self.assertEqual(fill.active_channels, default_active_channels)

        fill.active_channels = {textureset.ChannelType.BaseColor}
        self.assertEqual(fill.active_channels, {textureset.ChannelType.BaseColor})

        self.assertRaises(ValueError, fill.get_source)
        self.assertRaises(ValueError, fill.set_source, None, res)
        self.assertRaises(ValueError, fill.reset_source)

        self.assertRaises(RuntimeError, fill.get_source, textureset.ChannelType.BaseColor)

        fill.reset_material_source()
        for channel in [
                textureset.ChannelType.BaseColor, textureset.ChannelType.Metallic,
                textureset.ChannelType.Roughness, textureset.ChannelType.Normal,
                textureset.ChannelType.Height
        ]:
            src = fill.get_source(channel)
            self.assertIsInstance(src, source.SourceUniformColor)

    def test_source_editor_mixin_in_material_mode(self):
        """Test fill source interface in material mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_source_editor_mixin_in_material_mode(fill)

    def test_filllayer_source_editor_mixin_in_material_mode(self):
        """Test filllayer source interface in material mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_source_editor_mixin_in_material_mode(fill)

    def _test_set_source_in_material_mode_with_inactive_channel(self, fill):
        res = self.pbr_material_without_height
        src = fill.set_material_source(res)

        fill.set_source(textureset.ChannelType.Height, Color(0.8, 0.8, 0.8))
        self.assertEqual(fill.source_mode, source.SourceMode.Split)
        self.assertEqual(fill.active_channels, {textureset.ChannelType.Height})

    def test_set_source_in_material_mode_with_inactive_channel(self):
        """Test set source material with inactive channel"""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_set_source_in_material_mode_with_inactive_channel(fill)

    def test_filllayer_set_source_in_material_mode_with_inactive_channel(self):
        """Test filllayer set source material with inactive channel"""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_set_source_in_material_mode_with_inactive_channel(fill)

    def _test_reset_source_in_material_mode_with_inactive_channel(self, fill):
        res = self.pbr_material_without_height
        src = fill.set_material_source(res)

        fill.reset_source(textureset.ChannelType.Height)
        self.assertEqual(fill.source_mode, source.SourceMode.Split)
        self.assertEqual(fill.active_channels, {textureset.ChannelType.Height})

    def test_reset_source_in_material_mode_with_inactive_channel(self):
        """Test reset source material with inactive channel"""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_reset_source_in_material_mode_with_inactive_channel(fill)

    def test_filllayer_reset_source_in_material_mode_with_inactive_channel(self):
        """Test filllayer reset source material with inactive channel"""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_reset_source_in_material_mode_with_inactive_channel(fill)

    def _test_set_active_channels_in_material_mode_with_inactive_channel(self, fill):
        res = self.pbr_material_without_height
        src = fill.set_material_source(res)

        fill.active_channels = {textureset.ChannelType.Height}
        self.assertEqual(src.output_mapping[textureset.ChannelType.Height], "basecolor")

    def test_set_active_channels_in_material_mode_with_inactive_channel(self):
        """Test set active channels in material mode with inactive channel"""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_set_active_channels_in_material_mode_with_inactive_channel(fill)

    def test_filllayer_set_active_channels_in_material_mode_with_inactive_channel(self):
        """Test filllayer set active channels in material mode with inactive channel"""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_set_active_channels_in_material_mode_with_inactive_channel(fill)

    def _test_removing_source_updates_active_channels(self, fill):
        grey = Color(0.8, 0.8, 0.8)

        self.assertEqual(fill.active_channels, set())

        default_active_channels = {
            textureset.ChannelType.BaseColor,
            textureset.ChannelType.Metallic,
            textureset.ChannelType.Roughness,
            textureset.ChannelType.Height,
        }
        for channel in default_active_channels:
            fill.set_source(channel, grey)

        self.assertEqual(fill.active_channels, default_active_channels)

        channel = textureset.ChannelType.BaseColor
        _substance_painter.source.remove_fill_source(fill.uid(), channel)

        self.assertEqual(fill.active_channels, default_active_channels - {channel})

    def test_removing_source_updates_active_channels(self):
        """Test source procedural remove update active channels."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_removing_source_updates_active_channels(fill)

    def test_filllayer_removing_source_updates_active_channels(self):
        """Test filllayer source procedural remove update active channels."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_removing_source_updates_active_channels(fill)

    def _test_updating_active_channels_removes_source(self, fill):
        grey = Color(0.8, 0.8, 0.8)

        self.assertEqual(fill.active_channels, set())

        default_active_channels = {
            textureset.ChannelType.BaseColor,
            textureset.ChannelType.Metallic,
            textureset.ChannelType.Roughness,
            textureset.ChannelType.Height,
        }
        for channel in default_active_channels:
            fill.set_source(channel, grey)

        for channel in default_active_channels:
            src = fill.get_source(channel)
            self.assertIsInstance(src, source.SourceUniformColor)

        channel = textureset.ChannelType.BaseColor
        active_channels = default_active_channels - {channel}
        fill.active_channels = active_channels

        self.assertEqual(fill.get_source(channel), None)
        for channel in active_channels:
            src = fill.get_source(channel)
            self.assertIsInstance(src, source.SourceUniformColor)

    def test_updating_active_channels_removes_source(self):
        """Test source procedural active channels remove source."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_updating_active_channels_removes_source(fill)

    def test_filllayer_updating_active_channels_removes_source(self):
        """Test filllayer source procedural active channels remove source."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_updating_active_channels_removes_source(fill)

    def test_source_uniform_in_mask(self):
        """Test source uniform in mask."""
        grey = Color(0.8, 0.8, 0.8)
        blue = Color(0.2, 0.3, 0.8)

        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, grey)
        self.assertIsInstance(src, source.SourceUniformColor)
        self.assertEqual(fill.get_source(), src)
        self.assertColor3Equal(src.get_color(), grey)

        src.set_color(blue)
        self.assertColor3Equal(src.get_color(), blue)

    def test_source_uniform_in_content(self):
        """Test source uniform in content."""
        grey = Color(0.8, 0.8, 0.8)
        blue = Color(0.2, 0.3, 0.8)

        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(textureset.ChannelType.BaseColor, grey)
        self.assertIsInstance(src, source.SourceUniformColor)
        self.assertEqual(fill.get_source(textureset.ChannelType.BaseColor), src)
        self.assertColor3Equal(src.get_color(), grey)

        src.set_color(blue)
        self.assertColor3Equal(src.get_color(), blue)

    def test_source_bitmap_in_mask(self):
        """Test source bitmap in mask."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, fill.set_source, None, res)

        cymourai_id = resource.search("cymourai_id")[0].identifier()
        src = fill.set_source(None, cymourai_id)
        self.assertIsInstance(src, source.SourceBitmap)
        self.assertEqual(fill.get_source(), src)
        self.assertEqual(src.resource_id, cymourai_id)

    def test_source_bitmap_in_content(self):
        """Test source bitmap in content."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, fill.set_source, textureset.ChannelType.BaseColor, res)

        cymourai_id = resource.search("cymourai_id")[0].identifier()
        src = fill.set_source(textureset.ChannelType.BaseColor, cymourai_id)
        self.assertIsInstance(src, source.SourceBitmap)
        self.assertEqual(fill.get_source(textureset.ChannelType.BaseColor), src)
        self.assertEqual(src.resource_id, cymourai_id)

    def test_source_procedural_in_mask(self):
        """Test source procedural in mask."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)
        res = self.pbr_material_standard

        src = fill.set_source(None, res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(src.resource_id, res)

        self.assertEqual(src.active_output, 'basecolor')
        src.active_output = 'metallic'
        self.assertEqual(src.active_output, 'metallic')

        with self.assertRaises(ValueError):
            src.active_output = 'undefined-output'

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'diffuse'
        with self.assertRaises(ValueError):
            src.mask_output
        with self.assertRaises(ValueError):
            src.mask_output = 'undefined-output'

    def test_source_font_in_content(self):
        """Test source font in content."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(textureset.ChannelType.BaseColor, self.font)
        self.assertIsInstance(src, source.SourceFont)
        self.assertEqual(fill.get_source(textureset.ChannelType.BaseColor), src)
        self.assertEqual(src.resource_id, self.font)

    def test_source_font_in_mask(self):
        """Test source font in mask."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, self.font)
        self.assertIsInstance(src, source.SourceFont)
        self.assertEqual(fill.get_source(), src)
        self.assertEqual(src.resource_id, self.font)

    def test_source_procedural_in_content_in_split_mode(self):
        """Test source procedural in content in split mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        res = self.pbr_material_standard

        src = fill.set_source(textureset.ChannelType.BaseColor, res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(src.resource_id, res)

        self.assertEqual(src.active_output, 'basecolor')
        src.active_output = 'metallic'
        self.assertEqual(src.active_output, 'metallic')

        with self.assertRaises(ValueError):
            src.active_output = 'undefined-output'

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'diffuse'
        with self.assertRaises(ValueError):
            src.mask_output
        with self.assertRaises(ValueError):
            src.mask_output = 'undefined-output'

    def test_source_procedural_in_content_in_material_mode(self):
        """Test source procedural in content in material mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        res = self.pbr_material_standard

        src = fill.set_material_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(src.resource_id, res)

        self.assertEqual(len(src.output_mapping), 10)
        mapping = {
            textureset.ChannelType.BaseColor: 'basecolor',
            textureset.ChannelType.Metallic: 'metallic',
            textureset.ChannelType.Roughness: 'roughness',
            textureset.ChannelType.Normal: 'normal',
            textureset.ChannelType.Height: 'height'
        }
        for dst_chn, identifier in mapping.items():
            self.assertTrue(dst_chn in src.output_mapping)
            self.assertEqual(src.output_mapping[dst_chn], identifier)

        src.output_mapping[textureset.ChannelType.BaseColor] = 'metallic'

        new_mapping = {
            textureset.ChannelType.BaseColor: 'metallic',
            textureset.ChannelType.Metallic: 'metallic',
            textureset.ChannelType.Roughness: 'roughness',
            textureset.ChannelType.Normal: 'normal',
            textureset.ChannelType.Height: 'height'
        }
        for dst_chn, identifier in new_mapping.items():
            self.assertEqual(src.output_mapping[dst_chn], identifier)

        src.output_mapping[textureset.ChannelType.Ior] = 'basecolor'
        self.assertEqual(src.output_mapping[textureset.ChannelType.Ior], 'basecolor')
        self.assertEqual(len(src.output_mapping), 11)

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'undefined-output'

        self.assertEqual(src.mask_output, 'channels_Alpha')
        src.mask_output = 'opacity'
        self.assertEqual(src.mask_output, 'opacity')

        with self.assertRaises(ValueError):
            src.mask_output = 'undefined-output'

    def test_reference_from_mask_in_mask(self):
        """Test source reference from mask in mask."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor00")
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        self.assertEqual(src.alpha_matte, source.AlphaMatte.KeepAlpha)
        src.alpha_matte = source.AlphaMatte.ExtractAlpha
        self.assertEqual(src.alpha_matte, source.AlphaMatte.ExtractAlpha)

        with self.assertRaises(ValueError):
            src.referenced_channel
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.referenced_channel = textureset.ChannelType.BaseColor
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor] = textureset.ChannelType.BaseColor

    def test_reference_from_mask_in_content_in_split_mode(self):
        """Test source reference from mask in content."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor01")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(textureset.ChannelType.BaseColor, anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        self.assertEqual(src.alpha_matte, source.AlphaMatte.KeepAlpha)
        src.alpha_matte = source.AlphaMatte.DefaultBackgroundColor
        self.assertEqual(src.alpha_matte, source.AlphaMatte.DefaultBackgroundColor)

        with self.assertRaises(ValueError):
            src.referenced_channel
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.referenced_channel = textureset.ChannelType.BaseColor
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor] = textureset.ChannelType.BaseColor

    def test_reference_from_mask_in_content_in_material_mode(self):
        """Test source reference from mask in content."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor02")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_material_source(anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        with self.assertRaises(ValueError):
            src.alpha_matte
        with self.assertRaises(ValueError):
            src.alpha_matte = source.AlphaMatte.ExtractAlpha

        with self.assertRaises(ValueError):
            src.referenced_channel
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.referenced_channel = textureset.ChannelType.BaseColor
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor] = textureset.ChannelType.BaseColor

    def test_reference_from_content_in_mask(self):
        """Test source reference from content in mask."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor03")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        self.assertEqual(src.alpha_matte, source.AlphaMatte.KeepAlpha)
        src.alpha_matte = source.AlphaMatte.ExtractAlpha
        self.assertEqual(src.alpha_matte, source.AlphaMatte.ExtractAlpha)

        self.assertEqual(src.referenced_channel, textureset.ChannelType.BaseColor)
        src.referenced_channel = textureset.ChannelType.Metallic
        self.assertEqual(src.referenced_channel, textureset.ChannelType.Metallic)

        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.referenced_channel = textureset.ChannelType.Ior
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor] = textureset.ChannelType.Ior

    def test_reference_from_content_in_mask_no_basecolor(self):
        """Test source reference from content in mask on a material stack without base color channel."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        # Remove base color channel from the stack.
        # restore it at test cleanup to avoid impacting other tests
        stack = textureset.get_active_stack()
        base_color_format = stack.get_channel(textureset.ChannelType.BaseColor).format()
        stack.remove_channel(textureset.ChannelType.BaseColor)
        self.addCleanup(stack.add_channel, textureset.ChannelType.BaseColor, base_color_format)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor12")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        self.assertEqual(src.referenced_channel, textureset.ChannelType.Height)      # use first defined

    def test_reference_from_content_in_content_in_split_mode(self):
        """Test source reference from content in content in split mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor04")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(textureset.ChannelType.BaseColor, anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        self.assertEqual(src.alpha_matte, source.AlphaMatte.KeepAlpha)
        src.alpha_matte = source.AlphaMatte.ExtractAlpha
        self.assertEqual(src.alpha_matte, source.AlphaMatte.ExtractAlpha)

        self.assertEqual(src.referenced_channel, textureset.ChannelType.BaseColor)
        src.referenced_channel = textureset.ChannelType.Metallic
        self.assertEqual(src.referenced_channel, textureset.ChannelType.Metallic)

        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.referenced_channel = textureset.ChannelType.Ior
        with self.assertRaises(ValueError):
            src.channel_mapping[textureset.ChannelType.BaseColor] = textureset.ChannelType.Ior

    def test_reference_from_content_in_content_in_material_mode(self):
        """Test source reference from content in content in material mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor05")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_material_source(anchor)
        self.assertIsInstance(src, source.SourceReference)
        self.assertEqual(src.anchor, anchor)

        with self.assertRaises(ValueError):
            src.alpha_matte
        with self.assertRaises(ValueError):
            src.alpha_matte = source.AlphaMatte.ExtractAlpha

        self.assertEqual(len(src.channel_mapping), 5)

        channels = [
            textureset.ChannelType.BaseColor, textureset.ChannelType.Metallic,
            textureset.ChannelType.Roughness, textureset.ChannelType.Normal,
            textureset.ChannelType.Height
        ]
        for channel in channels:
            self.assertTrue(channel in src.channel_mapping)
            self.assertEqual(src.channel_mapping[channel], channel)

        mapping = {
            textureset.ChannelType.BaseColor: textureset.ChannelType.Metallic,
            textureset.ChannelType.Metallic: textureset.ChannelType.BaseColor,
            textureset.ChannelType.Roughness: textureset.ChannelType.Height,
            textureset.ChannelType.Normal: textureset.ChannelType.BaseColor,
            textureset.ChannelType.Height: textureset.ChannelType.Metallic
        }
        for dst_chn, src_chn in mapping.items():
            src.channel_mapping[dst_chn] = src_chn
            self.assertEqual(src.channel_mapping[dst_chn], src_chn)

    def test_reference_levels_from_mask_in_mask(self):
        """Test source reference levels property from mask in mask."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor06")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, anchor)
        params = src.get_levels()
        self.assertIsInstance(params, levels.LevelsParamsMono)
        self.assertAlmostEqual(params.input_min, 0.0)
        self.assertAlmostEqual(params.input_max, 1.0)
        self.assertAlmostEqual(params.gamma, 1.0)
        self.assertAlmostEqual(params.output_min, 0.0)
        self.assertAlmostEqual(params.output_max, 1.0)
        self.assertEqual(params.clamp, False)

        params.input_min = 0.11
        params.input_max = 0.21
        params.gamma = 0.31
        params.output_min = 0.41
        params.output_max = 0.51
        params.clamp = True
        src.set_levels(params)

        new_params = src.get_levels()
        self.assertAlmostEqual(new_params.input_min, params.input_min)
        self.assertAlmostEqual(new_params.input_max, params.input_max)
        self.assertAlmostEqual(new_params.gamma, params.gamma)
        self.assertAlmostEqual(new_params.output_min, params.output_min)
        self.assertAlmostEqual(new_params.output_max, params.output_max)
        self.assertEqual(new_params.clamp, params.clamp)

    def test_reference_levels_from_mask_in_content_in_split_mode(self):
        """Test source reference levels property from mask in content in split mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor07")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        channel = textureset.ChannelType.BaseColor
        src = fill.set_source(channel, anchor)
        params = src.get_levels()
        self.assertIsInstance(params, levels.LevelsParamsMono)
        self.assertAlmostEqual(params.input_min, 0.0)
        self.assertAlmostEqual(params.input_max, 1.0)
        self.assertAlmostEqual(params.gamma, 1.0)
        self.assertAlmostEqual(params.output_min, 0.0)
        self.assertAlmostEqual(params.output_max, 1.0)
        self.assertEqual(params.clamp, False)

    def test_reference_levels_from_mask_in_content_in_material_mode(self):
        """Test source reference levels property from mask in content in material mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor08")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_material_source(anchor)

        with self.assertRaises(ValueError):
            params = src.get_levels()
        with self.assertRaises(ValueError):
            params = levels.LevelsParamsMono()
            src.set_levels(params)

    def test_reference_levels_from_content_in_mask(self):
        """Test source reference levels property from content in mask."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)
        layer.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor09")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(None, anchor)
        params = src.get_levels()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertIterableFloatEqual(params.input_min, [0.0, 0.0, 0.0])
        self.assertIterableFloatEqual(params.input_max, [1.0, 1.0, 1.0])
        self.assertIterableFloatEqual(params.gamma, [1.0, 1.0, 1.0])
        self.assertIterableFloatEqual(params.output_min, [0.0, 0.0, 0.0])
        self.assertIterableFloatEqual(params.output_max, [1.0, 1.0, 1.0])
        self.assertEqual(params.clamp, False)

        params.input_min = [0.11] * 3
        params.input_max = [0.21] * 3
        params.gamma = [0.31] * 3
        params.output_min = [0.41] * 3
        params.output_max = [0.51] * 3
        params.clamp = True
        src.set_levels(params)

        new_params = src.get_levels()
        self.assertIterableFloatEqual(new_params.input_min, params.input_min)
        self.assertIterableFloatEqual(new_params.input_max, params.input_max)
        self.assertIterableFloatEqual(new_params.gamma, params.gamma)
        self.assertIterableFloatEqual(new_params.output_min, params.output_min)
        self.assertIterableFloatEqual(new_params.output_max, params.output_max)
        self.assertEqual(new_params.clamp, params.clamp)

    def test_reference_levels_from_content_in_content_in_split_mode(self):
        """Test source reference levels property from content in content in split mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor10")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        channel = textureset.ChannelType.BaseColor
        src = fill.set_source(channel, anchor)
        params = src.get_levels()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertIterableFloatEqual(params.input_min, [0.0, 0.0, 0.0])
        self.assertIterableFloatEqual(params.input_max, [1.0, 1.0, 1.0])
        self.assertIterableFloatEqual(params.gamma, [1.0, 1.0, 1.0])
        self.assertIterableFloatEqual(params.output_min, [0.0, 0.0, 0.0])
        self.assertIterableFloatEqual(params.output_max, [1.0, 1.0, 1.0])
        self.assertEqual(params.clamp, False)

    def test_reference_levels_from_content_in_content_in_material_mode(self):
        """Test source reference levels property from content in content in material mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_paint(pos)

        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor11")
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_material_source(anchor)

        with self.assertRaises(ValueError):
            params = src.get_levels()
        with self.assertRaises(ValueError):
            params = levels.LevelsParamsMono()
            src.set_levels(params)

    def test_reference_cycles_in_split_mode(self):
        """Test source reference cycles in split mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill_below = layerstack.insert_fill(pos)

        pos = layerstack.InsertPosition.above_node(fill_below)
        fill_above = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill_above, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor")

        fill_above.set_source(layerstack.ChannelType.BaseColor, Color(0.5, 0.5, 0.0))
        self.assertRaises(ValueError, fill_below.set_source, layerstack.ChannelType.BaseColor,
                          anchor)

    def test_reference_cycles_in_material_mode(self):
        """Test source reference cycles in material mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill_below = layerstack.insert_fill(pos)

        pos = layerstack.InsertPosition.above_node(fill_below)
        fill_above = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill_above, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor")

        fill_above.set_source(layerstack.ChannelType.BaseColor, Color(0.5, 0.5, 0.0))
        self.assertRaises(ValueError, fill_below.set_material_source, anchor)

    def _test_preset_in_material_mode(self, fill):
        fill.set_sources_from_preset(self.preset_metal_polished_material_mode)
        src = fill.get_material_source()
        self.assertEqual(src.resource_id.name, "metal_polished/metal_polished")

    def test_fill_effect_preset_in_material_mode(self):
        """Test setup fill effect with preset in material mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_preset_in_material_mode(fill)

    def test_fill_layer_preset_in_material_mode(self):
        """Test setup fill layer with preset in material mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_preset_in_material_mode(fill)

    def _test_preset_in_split_mode(self, fill):
        fill.set_sources_from_preset(self.preset_metal_brushed_basecolor_only)
        src = fill.get_source(textureset.ChannelType.BaseColor)
        self.assertEqual(src.resource_id.name, "metal_brushed/metal_brushed")

    def test_fill_effect_preset_in_split_mode(self):
        """Test setup fill effect with preset in split mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        self._test_preset_in_material_mode(fill)

    def test_fill_layer_preset_in_split_mode(self):
        """Test setup fill layer with preset in split mode."""
        pos = layerstack.InsertPosition.below_node(self.layer)
        fill = layerstack.insert_fill(pos)
        self._test_preset_in_material_mode(fill)
