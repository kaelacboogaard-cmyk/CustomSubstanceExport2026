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

"""Test layersack substance input parameters."""

import unittest

import _substance_painter

from . import resources, utilities
from substance_painter import event, layerstack, project, resource, source, textureset
from substance_painter.colormanagement import Color


class TestLayerStackSubstanceInput(unittest.TestCase, utilities.ComparisonUtils):
    """Test layersack substance input."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

        # Inputs names: Curvature, input, input_1
        asset_name, asset_path = resources.substance_input_test()
        resource.import_session_resource(asset_path, resource.Usage.GENERATOR)
        cls.generator = resource.search(asset_name)[0].identifier()

        cls.image = resource.import_session_resource(resources.test_image_path(),
                                                     resource.Usage.TEXTURE).identifier()
        cls.svg = resource.import_session_resource(resources.svg_shapes_path(),
                                                   resource.Usage.TEXTURE).identifier()

        resource.import_session_resource(resources.pbr_material_standard(),
                                         resource.Usage.BASE_MATERIAL)
        cls.substance = resource.search("PbrMaterialStandard")[0].identifier()

        cls.font = resource.import_session_resource(resources.test_font_path(),
                                                    resource.Usage.FONT).identifier()

        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    @classmethod
    def setup_generator(cls):
        pos = layerstack.InsertPosition.inside_node(cls.layer, layerstack.NodeStack.Content)
        generator = layerstack.insert_generator_effect(pos)
        layerstack.set_selected_nodes([generator])
        return generator.set_source(cls.generator)

    def test_substance_input_default_values(self):
        """Test Substance input default values"""
        src = self.setup_generator()

        curvature = src.get_source('curvature')
        self.assertIsInstance(curvature, source.SourceBitmap)
        self.assertEqual(
            curvature.resource_id,
            self.stack.material().get_mesh_map_resource(textureset.MeshMapUsage.Curvature))

        input_color = src.get_source('input')
        self.assertIsInstance(input_color, source.SourceUniformColor)
        self.assertColor3Equal(input_color.get_color(), Color(1.0, 0.0, 0.0))

        input_gray = src.get_source('input_1')
        self.assertIsInstance(input_gray, source.SourceUniformColor)
        self.assertColor3Equal(input_gray.get_color(), Color(0.7, 0.7, 0.7))

    def test_substance_input_reset(self):
        """Test Substance input reset"""
        src = self.setup_generator()

        for input in ['curvature', 'input', 'input_1']:
            input_src = src.set_source(input, self.image)
            self.assertIsInstance(input_src, source.SourceBitmap)
            self.assertEqual(input_src.resource_id, self.image)

        src.reset_source('input')
        input_color = src.get_source('input')
        self.assertIsInstance(input_color, source.SourceUniformColor)
        self.assertColor3Equal(input_color.get_color(), Color(1.0, 0.0, 0.0))

        src.reset_source('input_1')
        input_gray = src.get_source('input_1')
        self.assertIsInstance(input_gray, source.SourceUniformColor)
        self.assertColor3Equal(input_gray.get_color(), Color(0.7, 0.7, 0.7))

        src.reset_source('curvature')
        curvature = src.get_source('curvature')
        self.assertIsInstance(curvature, source.SourceBitmap)
        self.assertEqual(
            curvature.resource_id,
            self.stack.material().get_mesh_map_resource(textureset.MeshMapUsage.Curvature))

    def test_substance_input_remove(self):
        """Test Substance input remove"""
        src = self.setup_generator()

        for input in ['curvature', 'input', 'input_1']:
            input_src = src.set_source(input, self.image)
            self.assertIsInstance(input_src, source.SourceBitmap)
            self.assertEqual(input_src.resource_id, self.image)

        src.remove_source('input')
        input_color = src.get_source('input')
        self.assertIsInstance(input_color, source.SourceUniformColor)
        self.assertColor3Equal(input_color.get_color(), Color(1.0, 0.0, 0.0))

        src.remove_source('input_1')
        input_gray = src.get_source('input_1')
        self.assertIsInstance(input_gray, source.SourceUniformColor)
        self.assertColor3Equal(input_gray.get_color(), Color(0.7, 0.7, 0.7))

        src.remove_source('curvature')
        curvature = src.get_source('curvature')
        self.assertIsInstance(curvature, source.SourceUniformColor)
        self.assertColor3Equal(curvature.get_color(), Color(0.0, 0.0, 0.0))

    def test_substance_input_additional_map_plug_unplug(self):
        """Test Substance additional map plug / unplug"""
        src = self.setup_generator()

        # Remove the curvature of the project
        project_curvature = self.stack.material().get_mesh_map_resource(
            textureset.MeshMapUsage.Curvature)
        self.stack.material().set_mesh_map_resource(textureset.MeshMapUsage.Curvature, None)

        # Check that the input linked to the curvature still have a bitmap but
        # with an invalid resource url
        curvature = src.get_source('curvature')
        self.assertIsInstance(curvature, source.SourceBitmap)
        with self.assertRaises(ValueError):
            curvature.resource_id

        # Check the input source to a uniform
        src.set_source('curvature', Color(0.7, 0.7, 0.7))
        self.assertIsInstance(src.get_source('curvature'), source.SourceUniformColor)

        # Reset the input
        src.reset_source('curvature')

        # Check the input is linked back to the curvature but with a bitmap with an
        # invalid url
        curvature = src.get_source('curvature')
        self.assertIsInstance(src.get_source('curvature'), source.SourceBitmap)

        # Plug back the material curvature
        self.stack.material().set_mesh_map_resource(textureset.MeshMapUsage.Curvature,
                                                    project_curvature)
        # Check the input bitmap now have a valid url that target the material curvature resource
        self.assertEqual(curvature.resource_id, project_curvature)

    def test_substance_input_uniform(self):
        """Test Substance input with bitmap"""
        src = self.setup_generator()

        color = Color(0.8, 0.3, 0.5)
        src.set_source('input', color)
        input_src = src.get_source('input')
        self.assertIsInstance(input_src, source.SourceUniformColor)
        self.assertColor3Equal(input_src.get_color(), color)

    def test_substance_input_bitmap(self):
        """Test Substance input with bitmap"""
        src = self.setup_generator()

        src.set_source('input', self.image)
        input_src = src.get_source('input')
        self.assertIsInstance(input_src, source.SourceBitmap)
        self.assertEqual(input_src.resource_id, self.image)

    def test_substance_input_font(self):
        """Test Substance input with font"""
        src = self.setup_generator()

        input_src = src.set_source('input', self.font)
        self.assertIsInstance(input_src, source.SourceFont)
        self.assertEqual(src.get_source('input'), input_src)
        self.assertEqual(input_src.resource_id, self.font)

    def test_substance_input_vectorial(self):
        """Test Substance input with vectorial"""
        src = self.setup_generator()

        src.set_source('input', self.svg)
        input_src = src.get_source('input')
        self.assertIsInstance(input_src, source.SourceVectorial)
        self.assertEqual(input_src.resource_id, self.svg)

    def test_substance_input_substance(self):
        """Test Substance input with substance"""
        src = self.setup_generator()

        src.set_source('input', self.substance)
        input_src = src.get_source('input')
        self.assertIsInstance(input_src, source.SourceSubstance)
        self.assertEqual(input_src.resource_id, self.substance)

        self.assertEqual(input_src.active_output, 'basecolor')
        input_src.active_output = 'roughness'
        self.assertEqual(input_src.active_output, 'roughness')

        with self.assertRaises(ValueError):
            input_src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            input_src.output_mapping[textureset.ChannelType.BaseColor] = 'diffuse'
        with self.assertRaises(ValueError):
            input_src.active_output = 'undefined-output'

    def test_substance_input_reference_from_mask(self):
        """Test Substance input with reference from mask"""
        src = self.setup_generator()

        # Add anchor
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_fill(pos)
        layer.add_mask(layerstack.MaskBackground.White)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor00")

        input_src = src.set_source('input', anchor)
        self.assertIsInstance(input_src, source.SourceReference)
        self.assertEqual(input_src.anchor, anchor)

    def test_substance_input_reference_from_content(self):
        """Test Substance input with reference from content"""
        src = self.setup_generator()

        # Add anchor
        pos = layerstack.InsertPosition.below_node(self.layer)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor00")

        input_src = src.set_source('input', anchor)
        self.assertIsInstance(input_src, source.SourceReference)
        self.assertEqual(input_src.anchor, anchor)
        self.assertEqual(input_src.referenced_channel, textureset.ChannelType.BaseColor)
        input_src.referenced_channel = textureset.ChannelType.Metallic
        self.assertEqual(input_src.referenced_channel, textureset.ChannelType.Metallic)

    def test_substance_input_reference_cycle(self):
        """Test Substance input with reference cycle"""
        src = self.setup_generator()

        # Create a Fill with Anchor above the Generator
        pos = layerstack.InsertPosition.above_node(self.layer)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        anchor = layerstack.insert_anchor_point_effect(pos, "anchor00")

        # Cannot reference an anchor of a layer above the generator
        self.assertRaises(ValueError, src.set_source, 'input', anchor)
