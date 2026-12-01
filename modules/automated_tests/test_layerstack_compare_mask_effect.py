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

from . import resources
from substance_painter import layerstack, textureset


class TestLayerStackCompareMaskEffect(unittest.TestCase):
    """Test layerstack comapre mask effect."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 2.0)
        stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.Black)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def test_add_compare_mask_content(self):
        """Test adding a compare mask to a node content."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        self.assertRaises(ValueError, layerstack.insert_compare_mask_effect, position)

    def test_add_compare_mask(self):
        """Test adding a compare mask."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_compare_mask_effect(position)
        self.assertIsInstance(effect, layerstack.CompareMaskEffectNode)
        self.assertEqual(effect.get_type(), layerstack.NodeType.CompareMaskEffect)

        params = effect.get_parameters()

        self.assertEqual(params.channel, layerstack.ChannelType.Height)
        self.assertEqual(params.left_operand, layerstack.CompareMaskEffectOperand.ThisLayer)
        self.assertEqual(params.right_operand, layerstack.CompareMaskEffectOperand.LayersBelow)
        self.assertEqual(params.operation, layerstack.CompareMaskEffectOperation.GreaterThan)
        self.assertAlmostEqual(params.hardness, 0.9)

        layerstack.delete_node(effect)

    def test_update_compare_mask(self):
        """Test updating a compare mask."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_compare_mask_effect(position)

        new_channel = layerstack.ChannelType.Metallic
        new_left_operand = layerstack.CompareMaskEffectOperand.ThisMask
        new_right_operand = layerstack.CompareMaskEffectOperand.Constant
        new_operation = layerstack.CompareMaskEffectOperation.WithinTolerance
        new_constant = 0.1
        new_tolerance = 0.2
        new_hardness = 0.3

        params = layerstack.CompareMaskEffectParams(new_channel, new_left_operand,
                                                    new_right_operand, new_operation, new_constant,
                                                    new_tolerance, new_hardness)

        effect.set_parameters(params)
        params = effect.get_parameters()

        self.assertEqual(params.channel, new_channel)
        self.assertEqual(params.left_operand, new_left_operand)
        self.assertEqual(params.right_operand, new_right_operand)
        self.assertEqual(params.operation, new_operation)
        self.assertAlmostEqual(params.constant, new_constant)
        self.assertAlmostEqual(params.tolerance, new_tolerance)
        self.assertAlmostEqual(params.hardness, new_hardness)

        layerstack.delete_node(effect)
