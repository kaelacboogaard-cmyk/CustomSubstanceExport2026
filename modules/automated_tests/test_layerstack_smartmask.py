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

"""Test layerstack smart mask."""
import os
import tempfile
import unittest
import sys

import _substance_painter

from . import resources, utilities
from substance_painter import colormanagement, event, layerstack, project, resource, source, textureset


class TestLayerStackSmartMask(unittest.TestCase):
    """Test layerstack smart mask."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.Black)
        # Smart mask with 2 effects
        cls.res_url = resource.search("Concrete Edges")[0].identifier()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_insert_smart_mask_in_empty_layer(self):
        """Test insert a smart mask in an empty mask stack."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        new_nodes = layerstack.insert_smart_mask(position, self.res_url)

        self.assertEqual(len(new_nodes), 2)
        self.assertIsInstance(new_nodes[0], layerstack.FillEffectNode)
        self.assertEqual(new_nodes[0].get_name(), "Grunge Concrete")
        self.assertIsInstance(new_nodes[1], layerstack.GeneratorEffectNode)
        self.assertEqual(new_nodes[1].get_name(), "Mask Builder - Legacy")

        all_effects = self.layer.mask_effects()
        self.assertEqual(len(all_effects), 2)
        self.assertEqual(all_effects[0], new_nodes[0])
        self.assertEqual(all_effects[1], new_nodes[1])

        for effect in all_effects:
            layerstack.delete_node(effect)

    def test_insert_smart_mask_on_top(self):
        """Test insert a smart mask on the top of a non empty mask stack."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        node_b = layerstack.insert_filter_effect(position)
        node_a = layerstack.insert_filter_effect(position)

        new_nodes = layerstack.insert_smart_mask(position, self.res_url)

        self.assertEqual(len(new_nodes), 2)
        self.assertIsInstance(new_nodes[0], layerstack.FillEffectNode)
        self.assertEqual(new_nodes[0].get_name(), "Grunge Concrete")
        self.assertIsInstance(new_nodes[1], layerstack.GeneratorEffectNode)
        self.assertEqual(new_nodes[1].get_name(), "Mask Builder - Legacy")

        all_effects = self.layer.mask_effects()
        self.assertEqual(len(all_effects), 4)
        self.assertEqual(all_effects[0], new_nodes[0])
        self.assertEqual(all_effects[1], new_nodes[1])
        self.assertEqual(all_effects[2], node_a)
        self.assertEqual(all_effects[3], node_b)

        for effect in all_effects:
            layerstack.delete_node(effect)

    def test_insert_smart_mask_halfway(self):
        """Test insert a smart mask between 2 effects."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        node_b = layerstack.insert_filter_effect(position)
        node_a = layerstack.insert_filter_effect(position)

        position = layerstack.InsertPosition.below_node(node_a)
        new_nodes = layerstack.insert_smart_mask(position, self.res_url)

        self.assertEqual(len(new_nodes), 2)
        self.assertIsInstance(new_nodes[0], layerstack.FillEffectNode)
        self.assertEqual(new_nodes[0].get_name(), "Grunge Concrete")
        self.assertIsInstance(new_nodes[1], layerstack.GeneratorEffectNode)
        self.assertEqual(new_nodes[1].get_name(), "Mask Builder - Legacy")

        all_effects = self.layer.mask_effects()
        self.assertEqual(len(all_effects), 4)
        self.assertEqual(all_effects[0], node_a)
        self.assertEqual(all_effects[1], new_nodes[0])
        self.assertEqual(all_effects[2], new_nodes[1])
        self.assertEqual(all_effects[3], node_b)

        for effect in all_effects:
            layerstack.delete_node(effect)

    def test_insert_smart_mask_bottom(self):
        """Test insert smart mask at the bottom of non empty mask stack."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        node_b = layerstack.insert_filter_effect(position)
        node_a = layerstack.insert_filter_effect(position)

        position = layerstack.InsertPosition.below_node(node_b)
        new_nodes = layerstack.insert_smart_mask(position, self.res_url)

        self.assertEqual(len(new_nodes), 2)
        self.assertIsInstance(new_nodes[0], layerstack.FillEffectNode)
        self.assertEqual(new_nodes[0].get_name(), "Grunge Concrete")
        self.assertIsInstance(new_nodes[1], layerstack.GeneratorEffectNode)
        self.assertEqual(new_nodes[1].get_name(), "Mask Builder - Legacy")

        all_effects = self.layer.mask_effects()
        self.assertEqual(len(all_effects), 4)
        self.assertEqual(all_effects[0], node_a)
        self.assertEqual(all_effects[1], node_b)
        self.assertEqual(all_effects[2], new_nodes[0])
        self.assertEqual(all_effects[3], new_nodes[1])

        for effect in all_effects:
            layerstack.delete_node(effect)


class TestCreateLayerStackSmartMask(unittest.TestCase, utilities.ComparisonUtils):
    """Test create layerstack smart mask."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()

        cls.curvature = cls.stack.material().get_mesh_map_resource(
            textureset.MeshMapUsage.Curvature)

        cls.img = resource.import_session_resource(resources.test_image_path(),
                                                   resource.Usage.TEXTURE).identifier()

        asset_name, asset_path = resources.substance_input_test()
        generator_sbs = resource.import_session_resource(
            asset_path, resource.Usage.GENERATOR).children()[0].identifier()

        position = layerstack.InsertPosition.from_textureset_stack(cls.stack)
        cls.group = layerstack.insert_group(position)

        position = layerstack.InsertPosition.inside_node(cls.group, layerstack.NodeStack.Substack)
        cls.layer_without_mask = layerstack.insert_paint(position)
        cls.layer_with_mask = layerstack.insert_paint(position)
        cls.layer_with_mask.add_mask(layerstack.MaskBackground.Black)

        position = layerstack.InsertPosition.inside_node(cls.layer_with_mask,
                                                         layerstack.NodeStack.Content)
        cls.fill_in_content = layerstack.insert_fill(position)

        position = layerstack.InsertPosition.inside_node(cls.layer_with_mask,
                                                         layerstack.NodeStack.Mask)
        generator = layerstack.insert_generator_effect(position)
        generator.set_source(generator_sbs)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def setUp(self):
        self.stack.material().set_mesh_map_resource(textureset.MeshMapUsage.Curvature,
                                                    self.curvature)

    def test_create_smart_mask_on_effect(self):
        """Test create smart mask on group."""
        with self.assertRaises(ValueError):
            layerstack.create_smart_mask(self.fill_in_content, "preset0")

    def test_create_smart_mask_with_no_mask(self):
        """Test create smart mask with no mask."""
        with self.assertRaises(ValueError):
            layerstack.create_smart_mask(self.layer_without_mask, "preset1")

    def test_create_smart_mask_on_group(self):
        """Test create smart mask on group."""
        with self.assertRaises(ValueError):
            layerstack.create_smart_mask(self.group, "preset2")

    def test_create_smart_mask(self):
        """Test create smart mask."""
        res = layerstack.create_smart_mask(self.layer_with_mask, "preset3")

        # Change the project curvature to make sure aliases work
        self.stack.material().set_mesh_map_resource(textureset.MeshMapUsage.Curvature, self.img)

        position = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(position)
        layer.add_mask(layerstack.MaskBackground.Black)
        position = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        nodes = layerstack.insert_smart_mask(position, res.identifier())
        self.assertEqual(len(nodes), 1)
        self.assertIsInstance(nodes[0], layerstack.GeneratorEffectNode)
        self.assertIsInstance(nodes[0].get_source(), source.SourceSubstance)
        self.assertEqual(nodes[0].get_source().get_source('curvature').resource_id, self.img)

        _substance_painter.resource.delete_resource(res.handle)

class TestExportSmartMask(unittest.TestCase, utilities.ComparisonUtils):
    """Test export smart mask."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.layer_with_mask = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer_with_mask.add_mask(layerstack.MaskBackground.Black)
        cls.layer_without_mask = layerstack.insert_paint(layerstack.InsertPosition.from_textureset_stack(cls.stack))
        cls.temp_dir = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)
        cls.temp_dir.cleanup()

    def test_export_as_smart_mask_not_a_smart_mask(self):
        """Test export as smart mask not a smart mask."""
        with self.assertRaises(ValueError):
            layerstack.export_as_smart_mask(self.layer_without_mask, "preset4", self.temp_dir.name)

    def test_export_as_smart_mask(self):
        """Test export as smart mask."""
        layerstack.export_as_smart_mask(self.layer_with_mask, "preset6", self.temp_dir.name)
        smart_mask_file = os.path.join(self.temp_dir.name, "preset6.spmsk")
        self.assertTrue(os.path.exists(smart_mask_file))
        res = resource.import_project_resource(smart_mask_file, resource.Usage.SMART_MASK)
        self.assertIsNotNone(res)

    def test_export_as_smart_mask_create_path(self):
        """Test export as smart mask create path."""
        path = os.path.join(self.temp_dir.name, "new_folder")
        layerstack.export_as_smart_mask(self.layer_with_mask, "preset7", path)
        smart_mask_file = os.path.join(path, "preset7.spmsk")
        self.assertTrue(os.path.exists(smart_mask_file))
