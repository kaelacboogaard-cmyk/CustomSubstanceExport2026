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

"""Test layerstack paint."""

import unittest

import _substance_painter

from . import resources
from substance_painter import event, layerstack, project, textureset


class TestLayerStackPaint(unittest.TestCase):
    """Test layerstack paint."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.Black)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_insert_paint_effect(self):
        """Test insert a paint effect."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        paint_effect_content = layerstack.insert_paint(pos)

        self.assertIsInstance(paint_effect_content, layerstack.PaintEffectNode)
        self.assertEqual(paint_effect_content.get_type(), layerstack.NodeType.PaintEffect)

        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        paint_effect_mask = layerstack.insert_paint(pos)

        self.assertIsInstance(paint_effect_mask, layerstack.PaintEffectNode)
        self.assertEqual(paint_effect_mask.get_type(), layerstack.NodeType.PaintEffect)

        pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        paint_effect_stack = layerstack.insert_paint(pos)

        self.assertIsInstance(paint_effect_stack, layerstack.PaintLayerNode)
        self.assertEqual(paint_effect_stack.get_type(), layerstack.NodeType.PaintLayer)

        pos = layerstack.InsertPosition.below_node(self.layer)
        paint_effect_from_node = layerstack.insert_paint(pos)

        self.assertIsInstance(paint_effect_from_node, layerstack.PaintLayerNode)
        self.assertEqual(paint_effect_from_node.get_type(), layerstack.NodeType.PaintLayer)
