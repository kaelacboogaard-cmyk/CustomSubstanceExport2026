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

"""Test layersack selection"""

import random
import unittest

import _substance_painter

from . import resources
from substance_painter import event, layerstack, levels, project, resource, source, textureset


class TestLayerStackSelection(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        project.create(mesh_file_path=resources.test_2_ts_mesh_path())
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def assert_selection(self, selection):
        if not isinstance(selection, list):
            selection = [selection]
        key = lambda elem: elem.uid()
        self.assertEqual(
            sorted(selection, key=key),
            sorted(layerstack.get_selected_nodes(textureset.get_active_stack()), key=key))

    def _test_set_selection_type_mixin(self, selection_type):
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        paint = layerstack.insert_paint(pos)
        group = layerstack.insert_group(pos)

        current_selection = layerstack.get_selected_nodes(textureset.get_active_stack())
        layerstack.set_selection_type(fill, selection_type)
        self.assertEqual(layerstack.get_selection_type(fill), selection_type)
        self.assert_selection(current_selection)
        layerstack.set_selection_type(paint, selection_type)
        self.assertEqual(layerstack.get_selection_type(paint), selection_type)
        self.assert_selection(current_selection)
        layerstack.set_selection_type(group, selection_type)
        self.assertEqual(layerstack.get_selection_type(group), selection_type)
        self.assert_selection(current_selection)

    def test_select_content(self):
        """Test selecting content on different type of layers."""
        self._test_set_selection_type_mixin(layerstack.SelectionType.Content)

    def test_select_geometry_mask(self):
        """Test selecting geometry mask on different type of layers."""
        self._test_set_selection_type_mixin(layerstack.SelectionType.GeometryMask)

    def test_select_mask(self):
        """Test selecting mask on a layer with and without a mask."""
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        fill.add_mask(layerstack.MaskBackground.Black)
        current_selection = layerstack.get_selected_nodes(textureset.get_active_stack())
        layerstack.set_selection_type(fill, layerstack.SelectionType.Mask)
        self.assertEqual(layerstack.get_selection_type(fill), layerstack.SelectionType.Mask)
        self.assert_selection(current_selection)

        fill_no_mask = layerstack.insert_fill(pos)
        current_selection_type = layerstack.get_selection_type(fill_no_mask)
        with self.assertRaises(ValueError):
            layerstack.set_selection_type(fill_no_mask, layerstack.SelectionType.Mask)
        self.assertEqual(current_selection_type, layerstack.get_selection_type(fill_no_mask))

    def test_select_properties(self):
        """Test selecting properties only work for instance layer."""
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)

        with self.assertRaises(ValueError):
            layerstack.set_selection_type(fill, layerstack.SelectionType.Properties)

        instance = layerstack.instantiate(pos, fill)
        current_selection = layerstack.get_selected_nodes(textureset.get_active_stack())
        layerstack.set_selection_type(instance, layerstack.SelectionType.Properties)
        self.assertEqual(layerstack.get_selection_type(instance),
                         layerstack.SelectionType.Properties)
        self.assert_selection(current_selection)

        layerstack.set_selection_type(fill, layerstack.SelectionType.Properties)
        self.assertEqual(layerstack.get_selection_type(fill), layerstack.SelectionType.Properties)

    def test_set_selection_type_invalid_layer(self):
        """Test layer selection fails properly with invalid layers."""
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
        fill_effect = layerstack.insert_fill(pos)

        with self.assertRaises(ValueError):
            layerstack.set_selection_type(fill_effect, layerstack.SelectionType.Properties)

        with self.assertRaises(AttributeError):
            layerstack.set_selection_type(None, layerstack.SelectionType.Properties)

    def test_multi_selection_layers(self):
        """
        Test valid multi selection of layers with some groups and inner groups layers.
        This test shuffle many time the expected selection to make sure selecting layers
        is not order dependent.
        We need to assert that because the current low level implementation expect a selection
        sorted topologically and we don't want to impose that constraint in our python API.
        """
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        instance = layerstack.instantiate(pos, fill)
        paint = layerstack.insert_paint(pos)
        group = layerstack.insert_group(pos)
        pos = layerstack.InsertPosition.inside_node(group, layerstack.NodeStack.Substack)
        group_fill1 = layerstack.insert_fill(pos)
        group_fill2 = layerstack.insert_fill(pos)
        group_group = layerstack.insert_group(pos)
        pos = layerstack.InsertPosition.inside_node(group_group, layerstack.NodeStack.Substack)
        group_group_fill1 = layerstack.insert_fill(pos)
        group_group_fill2 = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.below_node(group)
        group2 = layerstack.insert_group(pos)
        pos = layerstack.InsertPosition.inside_node(group2, layerstack.NodeStack.Substack)
        group2_fill1 = layerstack.insert_fill(pos)
        group2_fill2 = layerstack.insert_fill(pos)

        selection = [
            fill, instance, group, group_fill2, group_group_fill1, group_group_fill2, group2_fill2
        ]
        for i in range(20):
            with self.subTest(iteration=i):
                random.shuffle(selection)
                layerstack.set_selected_nodes(selection)
                self.assert_selection(selection)

    def test_multi_selection_effects(self):
        """
        Test valid multi selection of effects.
        Check order independency as well (see above test for details)
        """
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
        fill_effect1 = layerstack.insert_fill(pos)
        fill_effect2 = layerstack.insert_fill(pos)

        selection = [fill_effect1, fill_effect2]
        layerstack.set_selected_nodes(selection)
        self.assert_selection(selection)

        selection = [fill_effect2, fill_effect1]
        layerstack.set_selected_nodes(selection)
        self.assert_selection(selection)

    def test_multi_selection_mixed_fails(self):
        """Test selecting a mix of effects and layers fails."""
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
        fill_effect = layerstack.insert_fill(pos)

        selection = [fill, fill_effect]
        with self.assertRaises(ValueError):
            layerstack.set_selected_nodes(selection)

    def test_mixing_layers_from_different_texturesets_fails(self):
        """Test selecting layers from 2 different texturesets fails."""

        def _setup_texture_set(name):
            pos = layerstack.InsertPosition.from_textureset_stack(textureset.Stack.from_name(name))
            return layerstack.insert_fill(pos)

        elem1 = [_setup_texture_set('MatCube1')]
        elem2 = [_setup_texture_set('MatCube2')]

        with self.assertRaises(ValueError):
            layerstack.set_selected_nodes(elem1 + elem2)

    def test_mixing_effects_from_different_texturesets_fails(self):
        """Test selecting effects from 2 different texturesets fails."""

        def _setup_texture_set(name):
            pos = layerstack.InsertPosition.from_textureset_stack(textureset.Stack.from_name(name))
            fill = layerstack.insert_fill(pos)
            pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
            return layerstack.insert_fill(pos)

        elem1 = [_setup_texture_set('MatCube1')]
        elem2 = [_setup_texture_set('MatCube2')]

        with self.assertRaises(ValueError):
            layerstack.set_selected_nodes(elem1 + elem2)

    def test_selecting_layers_non_active_textureset_fails(self):
        """Test selecting layers outside of the active stack fails."""
        pos = layerstack.InsertPosition.from_textureset_stack(
            textureset.Stack.from_name('MatCube2'))
        fill = layerstack.insert_fill(pos)
        with self.assertRaises(ValueError):
            layerstack.set_selected_nodes([fill])

    def test_selecting_effects_non_active_textureset_fails(self):
        """Test selecting effects outside of the active stack fails."""
        pos = layerstack.InsertPosition.from_textureset_stack(
            textureset.Stack.from_name('MatCube2'))
        fill = layerstack.insert_fill(pos)
        pos = layerstack.InsertPosition.inside_node(fill, layerstack.NodeStack.Content)
        fill_effect = layerstack.insert_fill(pos)
        with self.assertRaises(ValueError):
            layerstack.set_selected_nodes([fill_effect])

    def test_selecting_from_a_ScopedModification_fails(self):
        """Test selecting from a ScopedModification section fails."""
        with layerstack.ScopedModification("TestScoped"):
            pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
            fill = layerstack.insert_fill(pos)
            selection = [fill]
            selection_type = layerstack.SelectionType.GeometryMask
            with self.assertRaises(RuntimeError):
                layerstack.set_selected_nodes(selection)
            with self.assertRaises(RuntimeError):
                layerstack.set_selection_type(fill, selection_type)

        layerstack.set_selected_nodes(selection)
        self.assert_selection(selection)
        layerstack.set_selection_type(fill, selection_type)
        self.assertEqual(layerstack.get_selection_type(fill), selection_type)
