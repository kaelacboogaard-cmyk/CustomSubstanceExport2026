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

"""Test layerstack generator."""

import unittest

import _substance_painter

from . import resources
from substance_painter import event, layerstack, project, resource, source, textureset


class TestLayerStackGenerator(unittest.TestCase):
    """Test layerstack generator."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

        resource.import_session_resource(resources.generator_single_output(),
                                         resource.Usage.GENERATOR)
        cls.generator_single_output = resource.search("GeneratorSingleOutput")[0].identifier()

        resource.import_session_resource(resources.generator_two_outputs(),
                                         resource.Usage.GENERATOR)
        cls.generator_two_outputs = resource.search("GeneratorTwoOutputs")[0].identifier()

        resource.import_session_resource(resources.generator_disabled_output(),
                                         resource.Usage.GENERATOR)
        cls.generator_disabled_output = resource.search(
            "GeneratorWithDisabledOutput")[0].identifier()

        cls.stack = textureset.get_active_stack()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]
        cls.layer.add_mask(layerstack.MaskBackground.White)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def assertIterableFloatEqual(self, lhs, rhs, places=7, msg=None, delta=None):
        for x, y in zip(lhs, rhs):
            self.assertAlmostEqual(x, y, places, msg, delta)

    def test_insert_generator_effect(self):
        """Test insert generator effect."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)

        gen = layerstack.insert_generator_effect(pos)
        self.assertIsInstance(gen, layerstack.GeneratorEffectNode)
        self.assertEqual(gen.get_type(), layerstack.NodeType.GeneratorEffect)

        res = self.generator_single_output
        gen = layerstack.insert_generator_effect(pos, res)
        self.assertIsInstance(gen, layerstack.GeneratorEffectNode)
        self.assertEqual(gen.get_type(), layerstack.NodeType.GeneratorEffect)

        wrong_pos = layerstack.InsertPosition.from_textureset_stack(self.stack)
        self.assertRaises(ValueError, layerstack.insert_generator_effect, wrong_pos, res)

        bitmap = resource.search("cymourai_id")[0].identifier()
        self.assertRaises(ValueError, layerstack.insert_generator_effect, pos, bitmap)

        non_generator = resource.search("Concrete Asphalt")[0].identifier()
        self.assertRaises(ValueError, layerstack.insert_generator_effect, pos, non_generator)

    def test_source_in_mask(self):
        """Test source api for a generator in a mask."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        gen = layerstack.insert_generator_effect(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, gen.set_source, res)

        res = self.generator_single_output
        src = gen.set_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(gen.get_source(), src)
        self.assertEqual(src.resource_id, res)

        with self.assertRaises(ValueError):
            gen.active_channels
        with self.assertRaises(ValueError):
            gen.active_channels = {textureset.ChannelType.BaseColor}

        gen.remove_source()
        self.assertIsNone(gen.get_source())

    def test_source_in_content(self):
        """Test source api for a generator in a content."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        gen = layerstack.insert_generator_effect(pos)

        res = resource.ResourceID("invalid-context", "invalid-name", "invalid-version")
        self.assertRaises(ValueError, gen.set_source, res)

        res = self.generator_single_output
        src = gen.set_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(gen.get_source(), src)
        self.assertEqual(src.resource_id, res)

        default_active_channels = set(self.stack.all_channels().keys())
        self.assertEqual(gen.active_channels, default_active_channels)

        gen.active_channels = {textureset.ChannelType.BaseColor}
        self.assertEqual(gen.active_channels, {textureset.ChannelType.BaseColor})

        gen.remove_source()
        self.assertIsNone(gen.get_source())

    def test_source_procedural_in_mask_with_multi_outputs_generator(self):
        """Test source procedural in mask with a multi outputs generator."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)
        gen = layerstack.insert_generator_effect(pos)
        res = self.generator_two_outputs

        src = gen.set_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(src.resource_id, res)

        self.assertEqual(src.active_output, 'output')
        src.active_output = 'output_1'
        self.assertEqual(src.active_output, 'output_1')

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor]
        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'diffuse'
        with self.assertRaises(ValueError):
            src.active_output = 'undefined-output'

    def test_source_procedural_in_content_with_single_output_generator(self):
        """Test source procedural in content with a single output generator."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        gen = layerstack.insert_generator_effect(pos)
        res = self.generator_single_output

        src = gen.set_source(res)
        self.assertIsInstance(src, source.SourceSubstance)
        self.assertEqual(src.resource_id, res)

        # count unique channel types, without aliases, to compare with output mapping size
        unique_channel_types = set()
        for channel_type in textureset.ChannelType.__members__.values():
            unique_channel_types.add(channel_type)

        self.assertEqual(len(src.output_mapping), len(unique_channel_types))
        for dst_chn in src.output_mapping:
            self.assertEqual(src.output_mapping[dst_chn], 'output')

        with self.assertRaises(ValueError):
            src.output_mapping[textureset.ChannelType.BaseColor] = 'undefined-output'

    def test_source_procedural_in_content_with_disabled_output_generator(self):
        """Test source procedural in content with disabled output generator."""
        pos = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        gen = layerstack.insert_generator_effect(pos)
        src = gen.set_source(self.generator_disabled_output)

        channels = {
            textureset.ChannelType.BaseColor, textureset.ChannelType.Metallic,
            textureset.ChannelType.Roughness
        }
        self.assertEqual(gen.active_channels, channels)
