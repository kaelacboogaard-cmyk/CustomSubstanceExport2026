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

"""Test layerstack compare mask effect."""

import unittest

import _substance_painter
import substance_painter.event

from . import resources, utilities
from substance_painter import layerstack, textureset, resource
from substance_painter.colormanagement import Color


class TestLayerStackColorSelectionEffect(unittest.TestCase, utilities.ComparisonUtils):
    """Test layerstack color selection effect."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.Black)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def assertTupleAlmostEqual(self, a, b):
        for i in range(len(a)):
            self.assertAlmostEqual(a[i], b[i])

    def test_add_color_selection_content(self):
        """Test adding a color selection to a node content."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        self.assertRaises(ValueError, layerstack.insert_color_selection_effect, position)

    def test_add_color_selection(self):
        """Test adding a color selection mask."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_color_selection_effect(position)
        self.assertIsInstance(effect, layerstack.ColorSelectionEffectNode)
        self.assertEqual(effect.get_type(), layerstack.NodeType.ColorSelectionEffect)

        params = effect.get_parameters()

        self.assertAlmostEqual(params.output_value, 1.0)
        self.assertAlmostEqual(params.hardness, 1.0)
        self.assertAlmostEqual(params.tolerance, 0.1)
        self.assertEqual(params.background_color, layerstack.ColorSelectionBackgroundColor.Black)
        self.assertEqual(len(params.colors), 0)

        project_id_meshmap = self.stack.material().get_mesh_map_resource(textureset.MeshMapUsage.ID)
        self.assertEqual(params.id_mask, project_id_meshmap)

        layerstack.delete_node(effect)

    def test_update_color_selection(self):
        """Test updating a color selection."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_color_selection_effect(position)

        new_id_mask = None
        new_output_value = 0.1
        new_hardness = 0.2
        new_tolerance = 0.3
        new_background_color = layerstack.ColorSelectionBackgroundColor.White
        new_colors = [Color(0.1, 0.2, 0.3), Color(0.4, 0.5, 0.6)]

        params = layerstack.ColorSelectionEffectParams(new_id_mask, new_output_value, new_hardness,
                                                       new_tolerance, new_background_color,
                                                       new_colors)

        effect.set_parameters(params)
        params = effect.get_parameters()

        self.assertIsNone(params.id_mask)
        self.assertAlmostEqual(params.output_value, new_output_value)
        self.assertAlmostEqual(params.hardness, new_hardness)
        self.assertAlmostEqual(params.tolerance, new_tolerance)
        self.assertEqual(params.background_color, new_background_color)
        self.assertEqual(len(params.colors), len(new_colors))
        for i in range(len(params.colors)):
            self.assertColor3Equal(params.colors[i], new_colors[i])

        # Replace mask with another project resource image
        new_id_mask = self.stack.material().get_mesh_map_resource(textureset.MeshMapUsage.AO)
        params = layerstack.ColorSelectionEffectParams(new_id_mask, new_output_value, new_hardness,
                                                       new_tolerance, new_background_color,
                                                       new_colors)

        effect.set_parameters(params)
        params = effect.get_parameters()

        self.assertEqual(params.id_mask, new_id_mask)

        layerstack.delete_node(effect)
