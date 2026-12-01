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

"""Test layerstack filter."""

import unittest

import _substance_painter

from . import resources
from substance_painter import event, layerstack, project, resource, source, textureset


class TestLayerStackFilter(unittest.TestCase):
    """Test layerstack filter."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

        resource.import_session_resource(resources.filter_single_output(), resource.Usage.FILTER)
        cls.filter_single_output = resource.search("FilterSingleOutput")[0].identifier()

        resource.import_session_resource(resources.filter_multi_outputs(), resource.Usage.FILTER)
        cls.filter_multi_outputs = resource.search("FilterMultiOutputs")[0].identifier()

        resource.import_session_resource(resources.filter_disabled_output(), resource.Usage.FILTER)
        cls.filter_disabled_output = resource.search("FilterWithDisabledOutput")[0].identifier()

        resource.import_session_resource(resources.filter_invalid(), resource.Usage.FILTER)
        cls.filter_invalid = resource.search("FilterInvalid")[0].identifier()

        cls.filter_with_mesh_maps = resource.import_session_resource(
            resources.get_resource_path("filter_with_mesh_maps.sbsar"),
            resource.Usage.FILTER).children()[0].identifier()

        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.Black)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def assertIterableFloatEqual(self, lhs, rhs, places=7, msg=None, delta=None):
        for x, y in zip(lhs, rhs):
            self.assertAlmostEqual(x, y, places, msg, delta)

    def test_insert_filter_effect(self):
        """Test insert generator effect."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)

        filter = layerstack.insert_filter_effect(pos)
        self.assertIsInstance(filter, layerstack.FilterEffectNode)
        self.assertEqual(filter.get_type(), layerstack.NodeType.FilterEffect)

        res = self.filter_multi_outputs
        filter = layerstack.insert_filter_effect(pos, res)
        self.assertIsInstance(filter, layerstack.FilterEffectNode)
        self.assertEqual(filter.get_type(), layerstack.NodeType.FilterEffect)

        wrong_pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        self.assertRaises(ValueError, layerstack.insert_filter_effect, wrong_pos, res)

    def test_source_in_mask(self):
        """Test source api for a filter in a mask."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        filter = layerstack.insert_filter_effect(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, filter.set_source, res)

        res = self.filter_single_output
        src = filter.set_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(filter.get_source(), src)
        self.assertEqual(src.resource_id, res)

        with self.assertRaises(ValueError):
            filter.active_channels
        with self.assertRaises(ValueError):
            filter.active_channels = {textureset.ChannelType.BaseColor}

        filter.remove_source()
        self.assertIsNone(filter.get_source())

    def test_source_in_content(self):
        """Test source api for a filter in a content."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, filter.set_source, res)

        res = self.filter_multi_outputs
        src = filter.set_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(filter.get_source(), src)
        self.assertEqual(src.resource_id, res)

        default_active_channels = set(self.stack.all_channels().keys())
        self.assertEqual(filter.active_channels, default_active_channels)

        filter.active_channels = {textureset.ChannelType.BaseColor}
        self.assertEqual(filter.active_channels, {textureset.ChannelType.BaseColor})

        filter.remove_source()
        self.assertIsNone(filter.get_source())

    def test_source_procedural_in_mask_with_single_output_filter(self):
        """Test source procedural in mask with single output filter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        filter = layerstack.insert_filter_effect(pos)
        res = self.filter_single_output
        src = filter.set_source(res)

        self.assertEqual(src.active_output, 'output')
        with self.assertRaises(ValueError):
            src.active_output = 'basecolor'

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'diffuse'

    def test_source_procedural_in_mask_with_multi_outputs_filter(self):
        """Test source procedural in mask with multi outputs filter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        filter = layerstack.insert_filter_effect(pos)
        res = self.filter_multi_outputs

        self.assertRaises(ValueError, filter.set_source, res)
        self.assertRaises(ValueError, layerstack.insert_filter_effect, pos, res)

    def test_source_procedural_in_content_with_single_output_filter(self):
        """Test source procedural in content with single output filter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos)
        res = self.filter_single_output
        src = filter.set_source(res)

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'output'

    def test_source_procedural_in_content_with_multi_outputs_filter(self):
        """Test source procedural in content with multi outputs filter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos)
        res = self.filter_multi_outputs
        src = filter.set_source(res)

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'basecolor'

    def test_source_procedural_in_content_with_disabled_output_filter(self):
        """Test source procedural in content with disabled output filter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos)

        channels = set(self.stack.all_channels().keys())
        self.assertEqual(filter.active_channels, channels)

        src = filter.set_source(self.filter_disabled_output)
        self.assertEqual(filter.active_channels, channels - {textureset.ChannelType.Height})

    def test_filter_procedural_mesh_maps_inputs_default_values(self):
        """Test filter mesh maps inputs default value"""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos)

        src = filter.set_source(self.filter_with_mesh_maps)

        print(src.image_inputs)

        def _check_default_mesh_maps(name, mesh_map):
            mesh_map_source = src.get_source(name)
            self.assertIsInstance(mesh_map_source, source.SourceBitmap)
            self.assertEqual(mesh_map_source.resource_id,
                             self.stack.material().get_mesh_map_resource(mesh_map))

        _check_default_mesh_maps('ambient_occlusion', textureset.MeshMapUsage.AO)
        _check_default_mesh_maps('curvature', textureset.MeshMapUsage.Curvature)
        _check_default_mesh_maps('thickness', textureset.MeshMapUsage.Thickness)
        _check_default_mesh_maps('world_space_normals', textureset.MeshMapUsage.WorldSpaceNormal)
        _check_default_mesh_maps('normal_base', textureset.MeshMapUsage.Normal)
        _check_default_mesh_maps('id', textureset.MeshMapUsage.ID)
        _check_default_mesh_maps('position', textureset.MeshMapUsage.Position)

    def test_source_procedural_inputs_outputs(self):
        """Tests source procedural inputs/outputs getter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        fill = layerstack.insert_fill(pos)
        src = fill.set_material_source(self.filter_multi_outputs)
        identifiers = ['basecolor', 'roughness', 'metallic', 'height']
        self.assertEqual(src.image_inputs, identifiers)
        self.assertEqual(src.image_outputs, identifiers)

    def test_source_procedural_in_content_with_invalid_filter(self):
        """Test source procedural in content with invalid filter."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        filter = layerstack.insert_filter_effect(pos)
        res = self.filter_invalid

        self.assertRaises(ValueError, filter.set_source, res)
        self.assertRaises(ValueError, layerstack.insert_filter_effect, pos, res)
