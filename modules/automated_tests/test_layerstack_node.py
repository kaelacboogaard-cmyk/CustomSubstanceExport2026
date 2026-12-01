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

"""Test layerstack."""

import unittest

import _substance_painter
import substance_painter.event

from . import resources
from substance_painter import layerstack, project, textureset


class TestLayerStackNode(unittest.TestCase):
    """Test layerstack node."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.textureset = cls.stack.material()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def test_parent_texture_set(self):
        """Test layer parent texture set."""
        self.assertEqual(self.layer.get_texture_set(), self.textureset)

    def test_parent_stack(self):
        """Test layer parent stack."""
        self.assertEqual(self.layer.get_stack(), self.stack)

    def test_visible(self):
        """Test layer visible."""
        visible = False
        self.assertEqual(self.layer.is_visible(), True)
        self.layer.set_visible(visible)
        self.assertEqual(self.layer.is_visible(), visible)

    def test_name(self):
        """Test layer name."""
        name = "a name"
        self.assertTrue(self.layer.get_name())
        self.layer.set_name(name)
        self.assertEqual(self.layer.get_name(), name)

    def test_blending_mode(self):
        """Test layer blending mode."""
        basecolor = textureset.ChannelType.BaseColor
        multiply = layerstack.BlendingMode.Multiply
        normal = layerstack.BlendingMode.Normal
        self.assertEqual(self.layer.get_blending_mode(channel=basecolor), normal)
        self.layer.set_blending_mode(blending_mode=multiply, channel=basecolor)
        self.assertEqual(self.layer.get_blending_mode(channel=basecolor), multiply)

    def test_opacity(self):
        """Test layer opacity."""
        basecolor = textureset.ChannelType.BaseColor
        opacity = 0.5
        self.assertEqual(self.layer.get_opacity(channel=basecolor), 1.0)
        self.layer.set_opacity(opacity, channel=basecolor)
        self.assertEqual(self.layer.get_opacity(channel=basecolor), opacity)


class TestLayerStackLayerNode(unittest.TestCase):
    """Test layerstack layernode."""

    @classmethod
    def setUpClass(cls):
        project_settings = substance_painter.project.Settings(
            project_workflow=substance_painter.project.ProjectWorkflow.UVTile)
        substance_painter.project.create(mesh_file_path=resources.test_3_uv_tile_4_meshes_path(),
                                         settings=project_settings)
        resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 2.0)
        cls.stack = textureset.get_active_stack()
        cls.textureset = cls.stack.material()
        cls.layer = layerstack.get_root_layer_nodes(cls.stack)[0]

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def test_content_effects(self):
        """Test layernode content_effects."""
        self.assertEqual(self.layer.content_effects(), [])

        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Content)
        effect = layerstack.insert_fill(position)
        self.assertEqual(self.layer.content_effects(), [effect])

        layerstack.delete_node(effect)
        self.assertEqual(self.layer.content_effects(), [])

    def test_mask(self):
        """Test layernode mask."""
        self.assertFalse(self.layer.has_mask())
        self.assertEqual(self.layer.mask_effects(), [])

        white = layerstack.MaskBackground.White
        black = layerstack.MaskBackground.Black
        position = layerstack.InsertPosition.inside_node(self.layer, layerstack.NodeStack.Mask)

        self.assertRaises(ValueError, self.layer.remove_mask)
        self.assertRaises(ValueError, self.layer.get_mask_background)
        self.assertRaises(ValueError, self.layer.set_mask_background, white)
        self.assertRaises(ValueError, self.layer.is_mask_enabled)
        self.assertRaises(ValueError, self.layer.enable_mask, True)
        self.assertRaises(ValueError, layerstack.insert_fill, position)

        self.layer.add_mask(white)
        self.assertTrue(self.layer.has_mask())
        self.assertEqual(self.layer.get_mask_background(), white)
        self.assertEqual(self.layer.is_mask_enabled(), True)

        self.layer.enable_mask(False)
        self.assertEqual(self.layer.is_mask_enabled(), False)

        self.assertRaises(ValueError, self.layer.add_mask, black)

        self.layer.set_mask_background(black)
        self.assertEqual(self.layer.get_mask_background(), black)

        effect = layerstack.insert_fill(position)
        self.assertEqual(self.layer.mask_effects(), [effect])

        layerstack.delete_node(effect)
        self.assertEqual(self.layer.mask_effects(), [])

        self.layer.remove_mask()
        self.assertFalse(self.layer.has_mask())

class TestLayerStackGroupLayerNode(unittest.TestCase):
    """Test layerstack grouplayernode."""

    def test_collapsed(self):
        """Test grouplayer collapsed"""
        with resources.new_uv_tiles_project():
            stack = textureset.get_active_stack()
            position = layerstack.InsertPosition.from_textureset_stack(stack)

            group = layerstack.insert_group(position)
            self.assertIsInstance(group, layerstack.GroupLayerNode)
            self.assertEqual(group.sub_layers(), [])

            inside_group = layerstack.InsertPosition.inside_node(group,
                                                                 layerstack.NodeStack.Substack)
            layers = [layerstack.insert_fill(inside_group), layerstack.insert_fill(inside_group)]
            self.assertEqual(set(group.sub_layers()), set(layers))

            group.set_collapsed(True)
            self.assertTrue(group.is_collapsed())
            group.set_collapsed(False)
            self.assertFalse(group.is_collapsed())


class TestLayerInstanciate(unittest.TestCase):
    """Test layerstack instanciate."""

    def test_instanciate(self):
        """Test instanciate."""
        with resources.new_default_project():
            stack = textureset.get_active_stack()

            pos = layerstack.InsertPosition.from_textureset_stack(stack)
            fill0 = layerstack.insert_fill(pos)
            pos = layerstack.InsertPosition.inside_node(fill0, layerstack.NodeStack.Content)
            anchor = layerstack.insert_anchor_point_effect(pos, "anchor")

            pos = layerstack.InsertPosition.from_textureset_stack(stack)
            fill1 = layerstack.insert_fill(pos)
            src = fill1.set_material_source(anchor)
            self.assertEqual(src.anchor, anchor)

            pos = layerstack.InsertPosition.from_textureset_stack(stack)
            inst = layerstack.instantiate(pos, fill1)
            self.assertEqual(inst.instance_source(), fill1)
            self.assertEqual(fill1.instances(), [inst])
            self.assertEqual(src.anchor, None)

            layerstack.delete_node(inst)
            self.assertEqual(src.anchor, anchor)

    def test_instanciate_accross_textureset(self):
        """Test instanciate accross textureset."""
        project.create(mesh_file_path=resources.test_2_ts_mesh_path())
        with resources.wait_project_ready():
            stack0 = textureset.all_texture_sets()[0].all_stacks()[0]
            stack1 = textureset.all_texture_sets()[1].all_stacks()[0]

            pos = layerstack.InsertPosition.from_textureset_stack(stack0)
            fill0 = layerstack.insert_fill(pos)

            pos = layerstack.InsertPosition.from_textureset_stack(stack1)
            inst0 = layerstack.instantiate(pos, fill0)

            fill1 = layerstack.insert_fill(pos)
            pos = layerstack.InsertPosition.from_textureset_stack(stack0)
            inst1 = layerstack.instantiate(pos, fill1)

            self.assertEqual(inst0.instance_source(), fill0)
            self.assertEqual(fill0.instances(), [inst0])
            self.assertEqual(inst1.instance_source(), fill1)
            self.assertEqual(fill1.instances(), [inst1])

            settings = project.MeshReloadingSettings()
            settings.preserve_strokes = False
            status = resources.reload_mesh(resources.test_1_ts_mesh_path(), settings)
            self.assertEqual(status, substance_painter.project.ReloadMeshStatus.SUCCESS)
            self.assertEqual(inst0.instance_source(), fill0)
            self.assertEqual(fill0.instances(), [inst0])
            self.assertEqual(inst1.instance_source(), fill1)
            self.assertEqual(fill1.instances(), [inst1])
