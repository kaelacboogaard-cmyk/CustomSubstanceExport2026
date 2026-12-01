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

"""Test layerstack InsertPosition."""

import unittest

import _substance_painter

from . import resources, utilities
from substance_painter import event, layerstack, project, textureset


class TestLayerStackInsertPosition(unittest.TestCase):
    """Test layerstack InsertPosition."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def assertIsAbove(self, layer_above, layer_below):
        self.assertEqual(layer_above.get_next_sibling(), layer_below)
        self.assertEqual(layer_above, layer_below.get_previous_sibling())

    def assertIsBelow(self, layer_below, layer_above):
        self.assertIsAbove(layer_above, layer_below)

    def assertIsInside(self, sublayer, layer):
        self.assertEqual(layer, sublayer.get_parent())

    def test_insert_position_from_textureset_stack(self):
        """Test insert position from textureset stack."""
        utilities.clean_stack(self.stack)

        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_fill(pos)
        layer1 = layerstack.insert_fill(pos)
        self.assertIsAbove(layer1, layer0)

    def _test_insert_position_above(self, layer0):
        # insert above the top of the stack
        pos = layerstack.InsertPosition.above_node(layer0)
        layer1 = layerstack.insert_fill(pos)
        self.assertIsAbove(layer1, layer0)

        # insert above in the middle
        pos = layerstack.InsertPosition.above_node(layer0)
        layer2 = layerstack.insert_fill(pos)
        self.assertIsAbove(layer2, layer0)
        self.assertIsBelow(layer2, layer1)

    def test_insert_position_above(self):
        """Test insert position above."""
        utilities.clean_stack(self.stack)
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_fill(pos)
        self._test_insert_position_above(layer0)

    def test_insert_position_above_action(self):
        """Test insert position above."""
        utilities.clean_stack(self.stack)
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        fill = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
        layer0 = layerstack.insert_fill(pos)
        self._test_insert_position_above(layer0)

    def _test_insert_position_below(self, layer0):
        # insert below the bottom of the stack
        pos = layerstack.InsertPosition.below_node(layer0)
        layer1 = layerstack.insert_fill(pos)
        self.assertIsBelow(layer1, layer0)

        # insert below in the middle
        pos = layerstack.InsertPosition.below_node(layer0)
        layer2 = layerstack.insert_fill(pos)
        self.assertIsBelow(layer2, layer0)
        self.assertIsAbove(layer2, layer1)

    def test_insert_position_below(self):
        """Test insert position below."""
        utilities.clean_stack(self.stack)
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_fill(pos)
        self._test_insert_position_below(layer0)

    def test_insert_position_below_action(self):
        """Test insert position below."""
        utilities.clean_stack(self.stack)
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        fill = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
        layer0 = layerstack.insert_fill(pos)
        self._test_insert_position_below(layer0)

    def test_insert_position_inside_content(self):
        """Test insert position inside content."""
        utilities.clean_stack(self.stack)

        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_fill(pos)

        pos = layerstack.InsertPosition.inside_node(layer0, layerstack.NodeStack.Content)
        layer1 = layerstack.insert_fill(pos)
        self.assertIsInside(layer1, layer0)
        self.assertFalse(layer1.is_in_mask_stack())
        self.assertIsInstance(layer1, layerstack.FillEffectNode)

    def test_insert_position_inside_content_of_instance(self):
        """Test insert position inside content of instance."""
        utilities.clean_stack(self.stack)

        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_fill(pos)
        layer0_inst = layerstack.instantiate(pos, layer0)

        with self.assertRaises(ValueError):
            pos = layerstack.InsertPosition.inside_node(layer0_inst, layerstack.NodeStack.Content)
            layer1 = layerstack.insert_fill(pos)

    def test_insert_position_inside_mask(self):
        """Test insert position inside mask."""
        utilities.clean_stack(self.stack)

        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_fill(pos)
        layer0.add_mask(layerstack.MaskBackground.White)

        pos = layerstack.InsertPosition.inside_node(layer0, layerstack.NodeStack.Mask)
        layer1 = layerstack.insert_fill(pos)
        self.assertIsInside(layer1, layer0)
        self.assertTrue(layer1.is_in_mask_stack())
        self.assertIsInstance(layer1, layerstack.FillEffectNode)

    def test_insert_position_inside_substack(self):
        """Test insert position inside substack."""
        utilities.clean_stack(self.stack)

        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer0 = layerstack.insert_group(pos)

        pos = layerstack.InsertPosition.inside_node(layer0, layerstack.NodeStack.Substack)
        layer1 = layerstack.insert_fill(pos)
        self.assertIsInside(layer1, layer0)
        self.assertIsInstance(layer1, layerstack.FillLayerNode)

    def test_invalid_insert_position_invalid_node_id(self):
        """Test insert with invalid node id."""
        pos = layerstack.InsertPosition.above_node(layerstack.Node(0))
        self.assertRaises(ValueError, layerstack.insert_paint, pos)

    def test_invalid_insert_position_inside_substack(self):
        """Test insert inside substack of layer (not a group)."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Substack)
        self.assertRaises(ValueError, layerstack.insert_paint, pos)

    def test_invalid_insert_position_inside_instance_content(self):
        """Test insert inside content of instance."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        instance = layerstack.instantiate(pos, layer)
        pos = layerstack.InsertPosition.inside_node(instance, layerstack.NodeStack.Content)
        self.assertRaises(ValueError, layerstack.insert_paint, pos)

    def test_invalid_insert_position_inside_effect_content(self):
        """Test insert inside effect content."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(effect, layerstack.NodeStack.Content)
        self.assertRaises(ValueError, layerstack.insert_paint, pos)

    def test_invalid_insert_position_inside_effect_mask(self):
        """Test insert inside effect mask."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        layer.add_mask(layerstack.MaskBackground.Black)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(effect, layerstack.NodeStack.Mask)
        self.assertRaises(ValueError, layerstack.insert_paint, pos)

    def test_invalid_insert_position_layer_in_content_mask(self):
        """Test insert layer in content or mask stack."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        self.assertRaises(ValueError, layerstack.insert_group, pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Mask)
        self.assertRaises(ValueError, layerstack.insert_group, pos)

    def test_invalid_insert_position_layer_above_below_effect(self):
        """Test insert layer above or below effect."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.above_node(effect)
        self.assertRaises(ValueError, layerstack.insert_group, pos)
        pos = layerstack.InsertPosition.below_node(effect)
        self.assertRaises(ValueError, layerstack.insert_group, pos)

    def test_invalid_insert_position_effect_stack(self):
        """Test insert effect at the top of the stack."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        self.assertRaises(ValueError, layerstack.insert_generator_effect, pos)

    def test_invalid_insert_position_effect_above_below_layer(self):
        """Test insert effect above or below a layer."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.above_node(layer)
        self.assertRaises(ValueError, layerstack.insert_generator_effect, pos)
        pos = layerstack.InsertPosition.below_node(layer)
        self.assertRaises(ValueError, layerstack.insert_generator_effect, pos)

    def test_invalid_insert_position_effect_inside_substack(self):
        """Test insert effect inside a group substack."""
        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        layer = layerstack.insert_group(pos)
        pos = layerstack.InsertPosition.inside_node(layer, layerstack.NodeStack.Substack)
        self.assertRaises(ValueError, layerstack.insert_generator_effect, pos)
