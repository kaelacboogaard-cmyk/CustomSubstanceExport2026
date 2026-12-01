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

"""Test layerstack levels effect."""

import unittest

from statistics import mean

import _substance_painter
import substance_painter.event

from . import resources
from substance_painter import layerstack, levels, textureset


class TestLayerStackLevelsEffect(unittest.TestCase):
    """Test layerstack levels effect."""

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

    def assertTupleAlmostEqual(self, a, b):
        for i in range(len(a)):
            self.assertAlmostEqual(a[i], b[i])

    def test_add_levels_content(self):
        """Test adding a levels to a node content."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_levels_effect(position)
        self.assertIsInstance(effect, layerstack.LevelsEffectNode)
        self.assertEqual(effect.get_type(), layerstack.NodeType.LevelsEffect)
        self.assertEqual(effect.affected_channel, textureset.ChannelType.BaseColor)

        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertTupleAlmostEqual(params.input_min, [0.0, 0.0, 0.0])
        self.assertTupleAlmostEqual(params.input_max, [1.0, 1.0, 1.0])
        self.assertTupleAlmostEqual(params.gamma, [1.0, 1.0, 1.0])
        self.assertTupleAlmostEqual(params.output_min, [0.0, 0.0, 0.0])
        self.assertTupleAlmostEqual(params.output_max, [1.0, 1.0, 1.0])
        self.assertEqual(params.clamp, False)

        layerstack.delete_node(effect)

    def test_update_levels_params_rgb_from_rgb(self):
        """Test updating values of a rgb levels effect with rgb params."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_levels_effect(position)

        new_input_min = [0.11, 0.12, 0.13]
        new_input_max = [0.21, 0.22, 0.23]
        new_gamma = [0.31, 0.32, 0.33]
        new_output_min = [0.41, 0.42, 0.43]
        new_output_max = [0.51, 0.52, 0.53]
        new_clamp = True

        channel = textureset.ChannelType.Normal

        effect.affected_channel = channel
        self.assertEqual(effect.affected_channel, channel)

        params = levels.LevelsParamsRGB()
        params.input_min = new_input_min
        params.input_max = new_input_max
        params.gamma = new_gamma
        params.output_min = new_output_min
        params.output_max = new_output_max
        params.clamp = new_clamp

        effect.set_parameters(params)
        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertTupleAlmostEqual(params.input_min, new_input_min)
        self.assertTupleAlmostEqual(params.input_max, new_input_max)
        self.assertTupleAlmostEqual(params.gamma, new_gamma)
        self.assertTupleAlmostEqual(params.output_min, new_output_min)
        self.assertTupleAlmostEqual(params.output_max, new_output_max)
        self.assertEqual(params.clamp, new_clamp)

        layerstack.delete_node(effect)

    def test_update_levels_params_rgb_from_mono(self):
        """Test updating values of a rgb levels effect with mono params."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_levels_effect(position)

        new_input_min = 0.11
        new_input_max = 0.21
        new_gamma = 0.31
        new_output_min = 0.41
        new_output_max = 0.51
        new_clamp = True

        channel = textureset.ChannelType.Normal
        effect.affected_channel = channel
        self.assertEqual(effect.affected_channel, channel)

        params = levels.LevelsParamsMono()
        params.input_min = new_input_min
        params.input_max = new_input_max
        params.gamma = new_gamma
        params.output_min = new_output_min
        params.output_max = new_output_max
        params.clamp = new_clamp

        effect.set_parameters(params)
        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertTupleAlmostEqual(params.input_min, [new_input_min] * 3)
        self.assertTupleAlmostEqual(params.input_max, [new_input_max] * 3)
        self.assertTupleAlmostEqual(params.gamma, [new_gamma] * 3)
        self.assertTupleAlmostEqual(params.output_min, [new_output_min] * 3)
        self.assertTupleAlmostEqual(params.output_max, [new_output_max] * 3)
        self.assertEqual(params.clamp, new_clamp)

        layerstack.delete_node(effect)

    def test_update_levels_rgb_to_mono(self):
        """Test updating a levels effect from rgb to mono and vice versa."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_levels_effect(position)

        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertEqual(effect.affected_channel, textureset.ChannelType.BaseColor)

        channel = textureset.ChannelType.Metallic
        effect.affected_channel = channel
        effect.set_parameters(levels.LevelsParamsRGB())
        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsMono)

        channel = textureset.ChannelType.Normal
        effect.affected_channel = channel
        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsRGB)
        self.assertEqual(effect.affected_channel, channel)

        layerstack.delete_node(effect)

    def test_add_levels_mask(self):
        """Test adding a levels to a node mask."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_levels_effect(position)
        params = effect.get_parameters()

        self.assertIsInstance(params, levels.LevelsParamsMono)
        self.assertEqual(params.input_min, 0.0)
        self.assertEqual(params.input_max, 1.0)
        self.assertEqual(params.gamma, 1.0)
        self.assertEqual(params.output_min, 0.0)
        self.assertEqual(params.output_max, 1.0)
        self.assertEqual(params.clamp, False)

        with self.assertRaises(ValueError):
            effect.affected_channel
        with self.assertRaises(ValueError):
            effect.affected_channel = textureset.ChannelType.Normal

        layerstack.delete_node(effect)

    def test_update_levels_params_mono_from_mono(self):
        """Test updating values of a mono levels effect with mono params."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        effect = layerstack.insert_levels_effect(position)

        new_input_min = 0.11
        new_input_max = 0.21
        new_gamma = 0.31
        new_output_min = 0.41
        new_output_max = 0.51
        new_clamp = True

        params = levels.LevelsParamsMono()
        params.input_min = new_input_min
        params.input_max = new_input_max
        params.gamma = new_gamma
        params.output_min = new_output_min
        params.output_max = new_output_max
        params.clamp = new_clamp

        effect.set_parameters(params)

        params = effect.get_parameters()

        self.assertIsInstance(params, levels.LevelsParamsMono)
        self.assertAlmostEqual(params.input_min, new_input_min)
        self.assertAlmostEqual(params.input_max, new_input_max)
        self.assertAlmostEqual(params.gamma, new_gamma)
        self.assertAlmostEqual(params.output_min, new_output_min)
        self.assertAlmostEqual(params.output_max, new_output_max)
        self.assertEqual(params.clamp, new_clamp)

        layerstack.delete_node(effect)

    def test_update_levels_params_mono_from_rgb(self):
        """Test updating values of a mono levels effect with rgb params."""
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_levels_effect(position)

        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsRGB)

        channel = textureset.ChannelType.Metallic
        effect.affected_channel = channel

        params = effect.get_parameters()
        self.assertIsInstance(params, levels.LevelsParamsMono)

        new_input_min = [0.11, 0.12, 0.13]
        new_input_max = [0.21, 0.22, 0.23]
        new_gamma = [0.31, 0.32, 0.33]
        new_output_min = [0.41, 0.42, 0.43]
        new_output_max = [0.51, 0.52, 0.53]
        new_clamp = True

        params = levels.LevelsParamsRGB()
        params.input_min = new_input_min
        params.input_max = new_input_max
        params.gamma = new_gamma
        params.output_min = new_output_min
        params.output_max = new_output_max
        params.clamp = new_clamp

        effect.set_parameters(params)

        params = effect.get_parameters()

        self.assertIsInstance(params, levels.LevelsParamsMono)
        self.assertAlmostEqual(params.input_min, mean(new_input_min))
        self.assertAlmostEqual(params.input_max, mean(new_input_max))
        self.assertAlmostEqual(params.gamma, mean(new_gamma))
        self.assertAlmostEqual(params.output_min, mean(new_output_min))
        self.assertAlmostEqual(params.output_max, mean(new_output_max))
        self.assertEqual(params.clamp, new_clamp)

        layerstack.delete_node(effect)
