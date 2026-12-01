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

"""
Test layersack modifier
"""

import unittest

import _substance_painter

from . import resources
from PySide6 import QtGui
import shiboken6
from substance_painter import event, layerstack, project, resource, textureset


class TestLayerStackModifier(unittest.TestCase):

    def setUp(self):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        self.undostack = shiboken6.wrapInstance(_substance_painter.layerstack.undostack(),
                                                QtGui.QUndoStack)
        self.stack = textureset.get_active_stack()
        for layer in layerstack.get_root_layer_nodes(self.stack):
            layerstack.delete_node(layer)
        self.undostack.clear()

    def tearDown(self):
        _substance_painter.fiber.run_from_main(project.close)

    def test_layerstack_undostack_no_modifier(self):
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        fill = layerstack.insert_fill(pos)
        paint = layerstack.insert_paint(pos)
        group = layerstack.insert_group(pos)
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 3)
        self.assertEqual(self.undostack.count(), 3)
        self.assertEqual(self.undostack.index(), 3)

        self.undostack.undo()
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 2)
        self.assertEqual(self.undostack.count(), 3)
        self.assertEqual(self.undostack.index(), 2)

        self.undostack.undo()
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 1)
        self.assertEqual(self.undostack.count(), 3)
        self.assertEqual(self.undostack.index(), 1)

        self.undostack.undo()
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 0)
        self.assertEqual(self.undostack.count(), 3)
        self.assertEqual(self.undostack.index(), 0)

    def test_layerstack_undostack_with_modifier(self):
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        with layerstack.ScopedModification("TestScoped"):
            fill = layerstack.insert_fill(pos)
            paint = layerstack.insert_paint(pos)
            group = layerstack.insert_group(pos)
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 3)
        self.assertEqual(self.undostack.count(), 1)
        self.assertEqual(self.undostack.index(), 1)
        self.assertEqual(self.undostack.undoText(), "TestScoped")

        self.undostack.undo()
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 0)
        self.assertEqual(self.undostack.count(), 1)
        self.assertEqual(self.undostack.index(), 0)
        self.assertEqual(self.undostack.undoText(), "")

    def test_layerstack_error_thrown_within_nested_scoped_modifier(self):
        message = "Message"
        outer_scope = "OuterScope"
        inner_scope = "InnerScope"
        expected_message = f"""{message}
(from within ScopedModification "{inner_scope}")
(from within ScopedModification "{outer_scope}")"""
        with self.assertRaises(RuntimeError) as ctx:
            with layerstack.ScopedModification(outer_scope):
                with layerstack.ScopedModification(inner_scope):
                    raise RuntimeError(message)
        self.assertEqual(expected_message, str(ctx.exception))

    def test_layerstack_undostack_with_nested_modifier(self):
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        with layerstack.ScopedModification("TestScoped"):
            with layerstack.ScopedModification("NestedTestScoped"):
                fill = layerstack.insert_fill(pos)
                paint = layerstack.insert_paint(pos)
            group = layerstack.insert_group(pos)

        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 3)
        self.assertEqual(self.undostack.count(), 1)
        self.assertEqual(self.undostack.index(), 1)
        self.assertEqual(self.undostack.undoText(), "TestScoped")

    def test_layerstack_undostack_with_multiple_modifier(self):
        pos = layerstack.InsertPosition.from_textureset_stack(textureset.get_active_stack())
        with layerstack.ScopedModification("TestScoped1"):
            fill = layerstack.insert_fill(pos)
            paint = layerstack.insert_paint(pos)
        with layerstack.ScopedModification("TestScoped2"):
            group = layerstack.insert_group(pos)

        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 3)
        self.assertEqual(self.undostack.count(), 2)
        self.assertEqual(self.undostack.index(), 2)
        self.assertEqual(self.undostack.undoText(), "TestScoped2")

        self.undostack.undo()
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 2)
        self.assertEqual(self.undostack.count(), 2)
        self.assertEqual(self.undostack.index(), 1)
        self.assertEqual(self.undostack.undoText(), "TestScoped1")

        self.undostack.undo()
        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 0)
        self.assertEqual(self.undostack.count(), 2)
        self.assertEqual(self.undostack.index(), 0)
        self.assertEqual(self.undostack.undoText(), "")

    def test_layerstack_undostack_no_modifier_set_parameters(self):
        res = resource.import_project_resource(resources.test_substance_path(),
                                               resource.Usage.BASE_MATERIAL).children()[0]
        stack = textureset.get_active_stack()
        insert_position = layerstack.InsertPosition.from_textureset_stack(stack)
        fill_node = layerstack.insert_fill(insert_position)
        fill_node.set_material_source(res.identifier())
        material_source = fill_node.get_material_source()
        old_params = material_source.get_parameters()
        new_params = old_params.copy()
        new_params["LeafType"] = 4
        material_source.set_parameters(new_params)

        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 1)
        self.assertEqual(self.undostack.count(), 3)
        self.assertEqual(self.undostack.index(), 3)
        self.assertEqual(material_source.get_parameters(), new_params)

        self.undostack.undo()
        self.assertEqual(material_source.get_parameters(), old_params)

    def test_layerstack_undostack_with_modifier_set_parameters(self):
        res = resource.import_project_resource(resources.test_substance_path(),
                                               resource.Usage.BASE_MATERIAL).children()[0]
        stack = textureset.get_active_stack()
        insert_position = layerstack.InsertPosition.from_textureset_stack(stack)
        fill_node = layerstack.insert_fill(insert_position)
        fill_node.set_material_source(res.identifier())
        with layerstack.ScopedModification("TestScoped"):
            material_source = fill_node.get_material_source()
            old_params = material_source.get_parameters()
            new_params = old_params.copy()
            new_params["LeafType"] = 4
            material_source.set_parameters(new_params)

        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 1)
        self.assertEqual(self.undostack.count(), 3)
        self.assertEqual(self.undostack.index(), 3)
        self.assertEqual(self.undostack.undoText(), "TestScoped")
        self.assertEqual(material_source.get_parameters(), new_params)

        self.undostack.undo()
        self.assertEqual(material_source.get_parameters(), old_params)

    def test_layerstack_undostack_no_modifier_set_empty_parameters(self):
        res = resource.import_project_resource(resources.test_substance_path(),
                                               resource.Usage.BASE_MATERIAL).children()[0]
        stack = textureset.get_active_stack()
        insert_position = layerstack.InsertPosition.from_textureset_stack(stack)
        fill_node = layerstack.insert_fill(insert_position)
        fill_node.set_material_source(res.identifier())
        material_source = fill_node.get_material_source()
        old_params = material_source.get_parameters()
        material_source.set_parameters({})

        self.assertEqual(len(layerstack.get_root_layer_nodes(textureset.get_active_stack())), 1)
        self.assertEqual(self.undostack.count(), 2)
        self.assertEqual(self.undostack.index(), 2)
        self.assertEqual(material_source.get_parameters(), old_params)
