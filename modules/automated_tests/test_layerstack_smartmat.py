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

"""Test layerstack smart material."""

import os
import tempfile
import unittest
import sys

import _substance_painter

from . import resources, utilities
from substance_painter import colormanagement, event, layerstack, project, resource, source, textureset


class TestLayerStackSmartMaterial(unittest.TestCase, utilities.ComparisonUtils):
    """Test layerstack smart material."""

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
        resource.import_session_resource(asset_path, resource.Usage.GENERATOR)
        generator_sbs = resource.search(asset_name)[0].identifier()

        position = layerstack.InsertPosition.from_textureset_stack(cls.stack)
        cls.group = layerstack.insert_group(position)

        position = layerstack.InsertPosition.inside_node(cls.group, layerstack.NodeStack.Substack)
        cls.fill = layerstack.insert_fill(position)

        position = layerstack.InsertPosition.inside_node(cls.fill, layerstack.NodeStack.Content)
        cls.generator = layerstack.insert_generator_effect(position)
        cls.generator.set_source(generator_sbs)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def setUp(self):
        self.stack.material().set_mesh_map_resource(textureset.MeshMapUsage.Curvature,
                                                    self.curvature)

    def test_create_smart_material_on_fill(self):
        """Test create smart material on a fill."""
        with self.assertRaises(ValueError):
            layerstack.create_smart_material(self.fill, "preset0")

    def test_create_smart_material(self):
        """Test create smart material."""

        self.assertEqual(self.generator.get_source().get_source('curvature').resource_id,
                         self.curvature)

        res = layerstack.create_smart_material(self.group, "preset1")

        # Change the project curvature to make sure aliases work
        self.stack.material().set_mesh_map_resource(textureset.MeshMapUsage.Curvature, self.img)

        position = layerstack.InsertPosition.from_textureset_stack(self.stack)
        group = layerstack.insert_smart_material(position, res.identifier())
        self.assertIsInstance(group, layerstack.GroupLayerNode)
        self.assertEqual(len(group.sub_layers()), 1)
        self.assertIsInstance(group.sub_layers()[0], layerstack.FillLayerNode)
        fill = group.sub_layers()[0]
        self.assertEqual(len(fill.content_effects()), 1)
        self.assertIsInstance(fill.content_effects()[0], layerstack.GeneratorEffectNode)
        generator = fill.content_effects()[0]
        self.assertIsInstance(generator.get_source(), source.SourceSubstance)
        src = generator.get_source()
        self.assertEqual(src.get_source('curvature').resource_id, self.img)

        _substance_painter.resource.delete_resource(res.handle)


class TestExportSmartMaterial(unittest.TestCase, utilities.ComparisonUtils):
    """Test export smart material."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        position = layerstack.InsertPosition.from_textureset_stack(cls.stack)
        cls.group = layerstack.insert_group(position)
        position = layerstack.InsertPosition.inside_node(cls.group, layerstack.NodeStack.Substack)
        cls.fill = layerstack.insert_fill(position)
        cls.temp_dir = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)
        cls.temp_dir.cleanup()

    def test_export_as_smart_material_not_a_group(self):
        """Test export as smart material not a smart material."""
        with self.assertRaises(ValueError):
            layerstack.export_as_smart_material(self.fill, "smartmat0", self.temp_dir.name)

    def test_export_as_smart_material(self):
        """Test export as smart material."""
        layerstack.export_as_smart_material(self.group, "smartmat1", self.temp_dir.name)
        smart_material_file = os.path.join(self.temp_dir.name, "smartmat1.spsm")
        self.assertTrue(os.path.exists(smart_material_file))
        res = resource.import_project_resource(smart_material_file, resource.Usage.SMART_MATERIAL)
        self.assertIsNotNone(res)

    def test_export_as_smart_material_create_path(self):
        """Test export as smart material create path."""
        path = os.path.join(self.temp_dir.name, "new_folder")
        layerstack.export_as_smart_material(self.group, "smartmat2", path)
        smart_material_file = os.path.join(path, "smartmat2.spsm")
        self.assertTrue(os.path.exists(smart_material_file))
