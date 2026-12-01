##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2024 Adobe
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

"""Test layerstack source parameters."""

import platform
import sys
import unittest

import _substance_painter

from . import resources, utilities
from substance_painter import event, layerstack, project, resource, source, textureset
from substance_painter.colormanagement import Color


class TestLayerStackSourceParameters(unittest.TestCase, utilities.ComparisonUtils):
    """Test layerstack source parameters interface."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

        cls.svg = resource.import_session_resource(resources.svg_shapes_path(),
                                                   resource.Usage.TEXTURE).identifier()

        cls.font = resource.import_session_resource(resources.test_font_path(),
                                                    resource.Usage.FONT).identifier()

        resource.import_session_resource(resources.material_with_presets(),
                                         resource.Usage.BASE_MATERIAL)
        cls.substance_with_presets = resource.search("MaterialMultiplePreset")[0].identifier()

        resource.import_session_resource(resources.pbr_material_standard(),
                                         resource.Usage.BASE_MATERIAL)
        cls.pbr_material_standard = resource.search("PbrMaterialStandard")[0].identifier()

        resource.import_session_resource(resources.filter_single_output(), resource.Usage.FILTER)
        cls.filter_single_output = resource.search("FilterSingleOutput")[0].identifier()

        stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.White)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_source_font_parameters(self):
        """Test font source parameters in a fill action."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(textureset.ChannelType.BaseColor, self.font)
        self.assertIsInstance(src, source.SourceFont)

        params = src.get_parameters()
        self.assertIsInstance(params, source.SourceFontParams)
        self.assertEqual(params.text, "Lorem Ipsum")
        self.assertEqual(params.auto_size, True)
        self.assertAlmostEqual(params.size, 0.5)
        self.assertIterableFloatEqual(params.offset, (0.0, 0.0))
        self.assertAlmostEqual(params.line_spacing, 1.20)
        self.assertAlmostEqual(params.character_spacing, 0.0)
        self.assertEqual(params.horizontal_alignment, source.HorizontalAlignment.Left)
        self.assertEqual(params.vertical_alignment, source.VerticalAlignment.Middle)
        self.assertColor3Equal(params.color, Color(1.0, 1.0, 1.0), 6)
        self.assertColor3Equal(params.background_color, Color(0.0, 0.0, 0.0), 6)
        self.assertAlmostEqual(params.background_opacity, 0.0)
        self.assertEqual(params.resolution.mode, source.ResolutionMode.Auto)
        self.assertSequenceEqual(params.resolution.value, (1024, 1024))
        self.assertEqual(params.resolution.log2_offset, 0)
        # deprecated properties (read)
        self.assertEqual(params.resolution_mode, source.ResolutionMode.Auto)
        self.assertSequenceEqual(params.resolution_value, (1024, 1024))

        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.resolution.value = (3897, 1024)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.resolution.value = (64, 64)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.resolution.value = (8192, 8192)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.color = Color(10.0, 0.0, 0.0)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.background_color = Color(10.0, 0.0, 0.0)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.size = -3
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.background_opacity = 2.0

        params = src.get_parameters()
        params.text = "صباح الخير おはよう"
        params.auto_size = False
        params.size = 2
        params.line_spacing = 0.2
        params.character_spacing = 0.4
        params.offset = (0.0, 0.0)
        params.horizontal_alignment = source.HorizontalAlignment.Center
        params.vertical_alignment = source.VerticalAlignment.Middle
        params.color = Color(1.0, 1.0, 1.0)
        params.background_color = Color(1.0, 1.0, 1.0)
        params.background_opacity = 0.5
        params.resolution.mode = source.ResolutionMode.Manual
        params.resolution.value = (2048, 1024)
        params.resolution.log2_offset = 1

        src.set_parameters(params)
        new_params = src.get_parameters()
        self.assertEqual(new_params.text, params.text)
        self.assertEqual(new_params.auto_size, params.auto_size)
        self.assertAlmostEqual(new_params.size, params.size)
        self.assertIterableFloatEqual(new_params.offset, params.offset)
        self.assertAlmostEqual(new_params.line_spacing, params.line_spacing)
        self.assertAlmostEqual(new_params.character_spacing, params.character_spacing)
        self.assertEqual(new_params.horizontal_alignment, params.horizontal_alignment)
        self.assertEqual(new_params.vertical_alignment, params.vertical_alignment)
        self.assertColor3Equal(new_params.color, params.color, 6)
        self.assertColor3Equal(new_params.background_color, params.background_color, 6)
        self.assertAlmostEqual(new_params.background_opacity, params.background_opacity)
        self.assertEqual(new_params.resolution.mode, params.resolution.mode)
        self.assertSequenceEqual(new_params.resolution.value, params.resolution.value)
        self.assertEqual(new_params.resolution.log2_offset, params.resolution.log2_offset)

        params.resolution.mode = source.ResolutionMode.Asset
        with self.assertRaises(ValueError):
            src.set_parameters(params)

        # forbidden values
        params.resolution.mode = source.ResolutionMode.TextureSet
        with self.assertRaises(ValueError):
            src.set_parameters(params)
        params.resolution.mode = source.ResolutionMode.UVTile
        with self.assertRaises(ValueError):
            src.set_parameters(params)

        # deprecated 'Document' value
        params.resolution.mode = source.ResolutionMode.Document
        with self.assertRaises(ValueError):
            src.set_parameters(params)

        # deprecated 'Custom' value
        params.resolution.mode = source.ResolutionMode.Manual
        src.set_parameters(params)
        new_params = src.get_parameters()
        self.assertEqual(new_params.resolution.mode, source.ResolutionMode.Custom)
        self.assertEqual(new_params.resolution.mode, source.ResolutionMode.Manual)

        # deprecated properties (write)
        params.resolution_mode = source.ResolutionMode.Auto
        params.resolution_value = (512, 512)

        src.set_parameters(params)
        new_params = src.get_parameters()
        self.assertEqual(new_params.resolution_mode, params.resolution_mode)
        self.assertSequenceEqual(new_params.resolution_value, params.resolution_value)

    def test_source_vectorial_parameters_svg(self):
        """Test svg vectorial source parameters in a fill action."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_source(textureset.ChannelType.BaseColor, self.svg)
        self.assertIsInstance(src, source.SourceVectorial)

        params = src.get_parameters()
        self.assertIsInstance(params, source.SourceVectorialParams)
        self.assertEqual(params.artboard_id, "")
        self.assertEqual(params.scope, "")
        self.assertEqual(params.resolution.mode, source.ResolutionMode.Auto)
        self.assertSequenceEqual(params.resolution.value, [1024, 1024])
        self.assertEqual(params.resolution.log2_offset, 0)
        self.assertEqual(params.crop_area_mode, source.CropAreaMode.DocumentBounds)
        self.assertIterableFloatEqual(params.crop_area_value,
                                      [0., 0., 474.67999267578125, 498.2699890136719])
        self.assertEqual(params.fit_to_square, True)
        # deprecated properties (read)
        self.assertEqual(params.resolution_mode, source.ResolutionMode.Auto)
        self.assertSequenceEqual(params.resolution_value, [1024, 1024])

        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.resolution.value = (3897, 1024)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.resolution.value = (64, 64)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.resolution.value = (8192, 8192)
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.crop_area_value = [0.0, 0.0, -1.0, 1.0]
        with self.assertRaises(ValueError):
            params = src.get_parameters()
            params.crop_area_value = [0.0, 0.0, 1.0, -1.0]

        with self.assertRaises(TypeError):
            params = src.get_parameters()
            params.crop_area_mode = "should be a specific enum"
            src.set_parameters(params)

        params.artboard_id = "invalid-artboard_id"
        params.scope = "invalid-scope"
        params.resolution.mode = source.ResolutionMode.Custom
        params.resolution.value = [512, 512]
        params.resolution.log2_offset = 1
        params.crop_area_mode = source.CropAreaMode.Manual
        params.crop_area_value = [0.1, 0.2, 0.8, 0.9]
        params.fit_to_square = False
        src.set_parameters(params)

        new_params = src.get_parameters()
        self.assertEqual(new_params.artboard_id, params.artboard_id)
        self.assertEqual(new_params.scope, params.scope)
        self.assertEqual(new_params.resolution.mode, params.resolution.mode)
        self.assertSequenceEqual(new_params.resolution.value, params.resolution.value)
        self.assertEqual(new_params.resolution.log2_offset, params.resolution.log2_offset)
        self.assertEqual(new_params.crop_area_mode, params.crop_area_mode)
        self.assertIterableFloatEqual(new_params.crop_area_value, params.crop_area_value)
        self.assertEqual(new_params.fit_to_square, params.fit_to_square)
        self.assertIsInstance(new_params, source.SourceVectorialParams)

        # deprecated properties (write)
        params.resolution_mode = source.ResolutionMode.Asset
        params.resolution_value = (512, 512)

        src.set_parameters(params)
        new_params = src.get_parameters()
        self.assertEqual(new_params.resolution_mode, params.resolution_mode)
        self.assertSequenceEqual(new_params.resolution_value, params.resolution_value)

        # forbidden values
        params.resolution.mode = source.ResolutionMode.TextureSet
        with self.assertRaises(ValueError):
            src.set_parameters(params)
        params.resolution.mode = source.ResolutionMode.UVTile
        with self.assertRaises(ValueError):
            src.set_parameters(params)

        # deprecated 'Document' value
        params.resolution_mode = source.ResolutionMode.Document
        src.set_parameters(params)
        new_params = src.get_parameters()
        self.assertEqual(new_params.resolution_mode, source.ResolutionMode.Asset)
        self.assertEqual(new_params.resolution_mode, source.ResolutionMode.Document)

        # deprecated 'Custom' value
        params.resolution.mode = source.ResolutionMode.Manual
        src.set_parameters(params)
        new_params = src.get_parameters()
        self.assertEqual(new_params.resolution.mode, source.ResolutionMode.Custom)
        self.assertEqual(new_params.resolution.mode, source.ResolutionMode.Manual)

    @unittest.skipIf(sys.platform == "linux", "No Ai support on Linux")
    @unittest.skipIf(platform.system() == "Windows" and platform.machine() == "ARM64", "No Ai support on WinArm")
    def test_source_vectorial_parameters_ai(self):
        """Test ai vectorial source parameters in a fill action."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        ai = resource.import_session_resource(resources.ai_shapes_path(),
                                              resource.Usage.TEXTURE).identifier()

        src = fill.set_source(textureset.ChannelType.BaseColor, ai)
        self.assertIsInstance(src, source.SourceVectorial)

        params = src.get_parameters()
        self.assertIsInstance(params, source.SourceVectorialParams)
        self.assertEqual(params.artboard_id, "Artboard 1 - pink")
        self.assertEqual(params.scope, "")

    def test_source_procedural_presets(self):
        """Test source procedural presets in content in material mode."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)

        src = fill.set_material_source(self.substance_with_presets)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(src.resource_id, self.substance_with_presets)

        available_presets = src.get_preset_list()
        self.assertListEqual(available_presets, ["red", "blue"])

        src.apply_preset("red")
        self.assertColor4Equal(src.get_parameters()['outputcolor'], (Color(1.0, 0.5, 0.5), 1.0))

        src.apply_preset("blue")
        self.assertColor4Equal(src.get_parameters()['outputcolor'],
                               (Color(0.5019609928131104, 0.50196099281999999, 1.0), 1.0))

        with self.assertRaises(ValueError):
            src.apply_preset("invalid")

    def test_source_procedural_tweaks(self):
        """Test source procedural tweak api."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        src = fill.set_material_source(self.pbr_material_standard)

        names = {'outputcolor', '$randomseed'}
        self.assertEqual(set(src.get_parameters().keys()), names)
        self.assertEqual(set(src.get_properties().keys()), names)

        grey = (Color(0.8, 0.8, 0.8), 1.0)
        params = {'$randomseed': 2147483647, 'outputcolor': grey}
        src.set_parameters(params)
        self.assertEqual(src.get_parameters()['$randomseed'], 2147483647)
        self.assertColor4Equal(src.get_parameters()['outputcolor'], grey)
        self.assertColor4Equal(src.get_properties()['outputcolor'].value(), grey)

        params = {'$randomseed': -2147483648}
        src.set_parameters(params)
        self.assertEqual(src.get_parameters()['$randomseed'], -2147483648)

        with self.assertRaises(TypeError):
            params = {'$randomseed': 2147483648}
            src.set_parameters(params)

        with self.assertRaises(TypeError):
            params = {'$randomseed': "str"}
            src.set_parameters(params)

        with self.assertRaises(TypeError):
            params = {'$randomseed': {}}
            src.set_parameters(params)

        props = src.get_properties()
        for key in props:
            _ = props[key].value()
            _ = props[key].name()
            _ = props[key].label()
            _ = props[key].widget_type()
            _ = props[key].enum_values()
            _ = props[key].properties()

    def test_source_procedural_resolution(self):
        """Test source procedural resolution override."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        src = fill.set_material_source(self.pbr_material_standard)

        res = src.resolution
        self.assertIsInstance(res, source.ResolutionOverride)
        self.assertEqual(res.mode, source.ResolutionMode.Auto)
        self.assertSequenceEqual(res.value, [1024, 1024])
        self.assertEqual(res.log2_offset, 0)

        with self.assertRaises(ValueError):
            src.resolution.value = (3897, 1024)
        with self.assertRaises(ValueError):
            src.resolution.value = (64, 64)
        with self.assertRaises(ValueError):
            src.resolution.value = (8192, 8192)

        res.mode = source.ResolutionMode.Custom
        res.value = [512, 512]
        res.log2_offset = 1
        src.resolution = res

        new_res = src.resolution
        self.assertEqual(new_res.mode, res.mode)
        self.assertSequenceEqual(new_res.value, res.value)
        self.assertEqual(new_res.log2_offset, res.log2_offset)

        # deprecated 'Document' value
        res.mode = source.ResolutionMode.Document
        src.resolution = res
        self.assertEqual(src.resolution.mode, source.ResolutionMode.Asset)
        self.assertEqual(src.resolution.mode, source.ResolutionMode.Document)

        # deprecated 'Custom' value
        res.mode = source.ResolutionMode.Manual
        src.resolution = res
        new_params = src.get_parameters()
        self.assertEqual(src.resolution.mode, source.ResolutionMode.Custom)
        self.assertEqual(src.resolution.mode, source.ResolutionMode.Manual)

    def test_filter_procedural_resolution(self):
        """Test filter procedural resolution override."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos, self.filter_single_output)
        self.assertIsInstance(filter, layerstack.FilterEffectNode)
        src = filter.get_source()
        self.assertIsInstance(src, source.SourceSubstance)

        with self.assertRaises(ValueError):
            res = src.resolution

        res = source.ResolutionOverride(source.ResolutionMode.Auto, [1024, 1024], 0)
        with self.assertRaises(ValueError):
            src.resolution = res
