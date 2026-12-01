##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2025 Adobe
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

"""Test layerstack fill layer symmetry."""

import copy
from dataclasses import replace
import unittest

from PySide6 import QtGui
import shiboken6

import _substance_painter

from . import resources
from . import utilities
from substance_painter import event, layerstack, project, textureset


class TestLayerStackFillSymmetry(unittest.TestCase, utilities.ComparisonUtils):
    """Test layerstack fill layer symmetry."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.default_params = layerstack.MirrorSymmetryParams()
        cls.default_params.axis = layerstack.SymmetryAxis.X
        cls.default_params.flip_u = False
        cls.default_params.flip_v = False
        cls.default_params.axis_position = [0, 0, 0]

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def setUp(self):
        # Insert a fresh fill layer with 3d projection mode
        stack = textureset.get_active_stack()
        insert_position = layerstack.InsertPosition.from_textureset_stack(stack)
        self.fill_layer = layerstack.insert_fill(insert_position)
        self.fill_layer.set_projection_mode(layerstack.ProjectionMode.Triplanar)

    def assertSameSymmetryParams(self, lhs: layerstack.SymmetryParams,
                                 rhs: layerstack.SymmetryParams):

        def assert_common_params(lhs, rhs):
            self.assertEqual(lhs.axis, rhs.axis)
            self.assertEqual(lhs.flip_u, rhs.flip_u)
            self.assertEqual(lhs.flip_v, rhs.flip_v)
            self.assertIterableFloatEqual(lhs.axis_position, rhs.axis_position, 2)

        if isinstance(lhs, layerstack.MirrorSymmetryParams):
            self.assertIsInstance(rhs, layerstack.MirrorSymmetryParams)
            assert_common_params(lhs, rhs)

        elif isinstance(lhs, layerstack.RadialSymmetryParams):
            self.assertIsInstance(rhs, layerstack.RadialSymmetryParams)
            assert_common_params(lhs, rhs)
            self.assertAlmostEqual(lhs.angle_span, rhs.angle_span, 2)
            self.assertEqual(lhs.count, rhs.count)

        else:
            self.fail("Unexpected symmetry param types")

    def test_symmetry_default_params_when_disabled(self):
        """Test default symmetry params when symmetry is disabled."""
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, self.default_params)

    def test_symmetry_default_params_when_enabled(self):
        """Test default symmetry params when symmetry is enabled."""
        self.fill_layer.set_symmetry_enabled(True)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, self.default_params)

    def test_symmetry_not_available(self):
        """Test symmetry is not available in other contexts than 3D project fill layer."""
        self.assertTrue(layerstack.is_3d_projection_mode(layerstack.ProjectionMode.Triplanar))
        # Symmetry available: check that it doesn't raise
        self.fill_layer.is_symmetry_enabled()

        self.assertFalse(layerstack.is_3d_projection_mode(layerstack.ProjectionMode.Fill))
        self.fill_layer.set_projection_mode(layerstack.ProjectionMode.Fill)
        with self.assertRaises(ValueError):
            self.fill_layer.is_symmetry_enabled()

    def test_symmetry_enable(self):
        """Test symmetry enabled state."""
        self.assertFalse(self.fill_layer.is_symmetry_enabled())
        self.fill_layer.set_symmetry_enabled(True)
        self.assertTrue(self.fill_layer.is_symmetry_enabled())
        self.fill_layer.set_symmetry_enabled(False)
        self.assertFalse(self.fill_layer.is_symmetry_enabled())

    def test_settings_enabled_or_disabled(self):
        """Whether symmetry is enabled or disabled, settings should be set."""
        new_params = layerstack.MirrorSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.Y
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertFalse(self.fill_layer.is_symmetry_enabled())
        self.assertEqual(params.axis, new_params.axis)

        self.fill_layer.set_symmetry_enabled(True)
        new_params.axis = layerstack.SymmetryAxis.Z
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertTrue(self.fill_layer.is_symmetry_enabled())
        self.assertEqual(params.axis, new_params.axis)

    def test_parameters_untouched_when_enable_disable_symmetry(self):
        """Test that parameters are untouched when enabling/disabling symmetry."""
        new_params = layerstack.RadialSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.X
        new_params.flip_u = True
        new_params.flip_v = True
        new_params.axis_position = [0.1, 0.2, 0.3]
        new_params.angle_span = 70
        new_params.count = 10

        expected_params = replace(new_params, axis_position=[0] + new_params.axis_position[1:])

        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_enabled(True)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_enabled(False)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, expected_params)

    def test_mirror_symmetry_settings(self):
        """Test mirror symmetry settings."""
        new_params = layerstack.MirrorSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.X
        new_params.flip_u = True
        new_params.flip_v = False
        new_params.axis_position = [0.1, 0.2, 0.3]

        self.fill_layer.set_symmetry_parameters(new_params)
        # Setting parameters should not enable symmetry
        self.assertFalse(self.fill_layer.is_symmetry_enabled())
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(new_params, axis_position=[new_params.axis_position[0], 0, 0])
        self.assertSameSymmetryParams(params, expected_params)

        new_params.axis = layerstack.SymmetryAxis.Y
        new_params.flip_u = False
        new_params.flip_v = True
        new_params.axis_position = [0.4, 0.5, 0.6]

        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(new_params, axis_position=[0, new_params.axis_position[1], 0])
        self.assertSameSymmetryParams(params, expected_params)

    def test_radial_symmetry_settings(self):
        """Test radial symmetry settings."""
        new_params = layerstack.RadialSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.X
        new_params.flip_u = True
        new_params.flip_v = False
        new_params.axis_position = [0.1, 0.2, 0.3]
        new_params.angle_span = 70
        new_params.count = 10

        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(new_params, axis_position=[0] + new_params.axis_position[1:])
        self.assertSameSymmetryParams(params, expected_params)

        new_params.axis = layerstack.SymmetryAxis.Y
        new_params.flip_u = False
        new_params.flip_v = True
        new_params.axis_position = [0.4, 0.5, 0.6]
        new_params.angle_span = 100
        new_params.count = 3

        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(
            new_params, axis_position=[new_params.axis_position[0], 0, new_params.axis_position[2]])
        self.assertSameSymmetryParams(params, expected_params)

    def test_out_of_range_radial_settings(self):
        """Test out of range mirror symmetry settings."""
        in_range_params = layerstack.RadialSymmetryParams()
        in_range_params.axis = layerstack.SymmetryAxis.X
        in_range_params.axis_position = [0, 0, 0]
        in_range_params.angle_span = 360
        in_range_params.count = 4
        in_range_params.flip_u = False
        in_range_params.flip_v = False

        self.fill_layer.set_symmetry_parameters(in_range_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.axis_position = [0, 20, 20]
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(in_range_params, axis_position=[0, 10, 10])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(in_range_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.axis_position = [0, -20, -20]
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(in_range_params, axis_position=[0, -10, -10])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(in_range_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.count = 1000
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(in_range_params, count=16)
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(in_range_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.count = 0
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(in_range_params, count=2)
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(in_range_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.angle_span = 1000
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(in_range_params, angle_span=360)
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(in_range_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.angle_span = -1000
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(in_range_params, angle_span=-360)
        self.assertSameSymmetryParams(params, expected_params)

    def test_unitary_symmetry_parameters(self):
        """Test that unitary symmetry params can be set without affecting other params."""
        known_params = layerstack.RadialSymmetryParams()
        known_params.axis = layerstack.SymmetryAxis.X
        known_params.flip_u = True
        known_params.flip_v = False
        known_params.axis_position = [0.1, 0.2, 0.3]
        known_params.angle_span = 70
        known_params.count = 10

        self.fill_layer.set_symmetry_parameters(known_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.Y
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(known_params,
                                  axis=new_params.axis,
                                  axis_position=[0, 0, known_params.axis_position[2]])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(known_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.flip_u = False
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(known_params,
                                  flip_u=new_params.flip_u,
                                  axis_position=[0] + known_params.axis_position[1:])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(known_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.flip_v = True
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(known_params,
                                  flip_v=new_params.flip_v,
                                  axis_position=[0] + known_params.axis_position[1:])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(known_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.axis_position = [0.4, 0.5, 0.6]
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(known_params, axis_position=[0] + new_params.axis_position[1:])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(known_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.angle_span = 80
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(known_params,
                                  angle_span=new_params.angle_span,
                                  axis_position=[0] + known_params.axis_position[1:])
        self.assertSameSymmetryParams(params, expected_params)

        self.fill_layer.set_symmetry_parameters(known_params)
        new_params = layerstack.RadialSymmetryParams()
        new_params.count = 8
        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        expected_params = replace(known_params,
                                  count=new_params.count,
                                  axis_position=[0] + known_params.axis_position[1:])
        self.assertSameSymmetryParams(params, expected_params)

    def test_symmetry_undo_redo(self):
        undostack = shiboken6.wrapInstance(_substance_painter.layerstack.undostack(),
                                           QtGui.QUndoStack)
        undostack.clear()

        new_params = layerstack.MirrorSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.X
        new_params.flip_u = True
        new_params.flip_v = False
        new_params.axis_position = [0.1, 0.0, 0.0]

        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, new_params)

        self.assertEqual(undostack.count(), 1)

        undostack.undo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertEqual(params, self.default_params)

        undostack.redo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, new_params)

    def test_symmetry_undo_redo_2(self):
        undostack = shiboken6.wrapInstance(_substance_painter.layerstack.undostack(),
                                           QtGui.QUndoStack)
        undostack.clear()

        first_params = layerstack.MirrorSymmetryParams()
        first_params.axis = layerstack.SymmetryAxis.X
        first_params.flip_u = True
        first_params.flip_v = False
        first_params.axis_position = [0.1, 0.0, 0.0]

        self.fill_layer.set_symmetry_parameters(first_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, first_params)

        self.assertEqual(undostack.count(), 1)

        new_params = layerstack.RadialSymmetryParams()
        new_params.axis = layerstack.SymmetryAxis.X
        new_params.flip_u = False
        new_params.flip_v = True
        new_params.axis_position = [0.0, 0.2, 0.3]
        new_params.angle_span = 70
        new_params.count = 10

        self.fill_layer.set_symmetry_parameters(new_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, new_params)

        self.assertEqual(undostack.count(), 2)

        undostack.undo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, first_params)

        undostack.undo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertEqual(params, self.default_params)

        undostack.redo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, first_params)

        undostack.redo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, new_params)

    def test_symmetry_scoped_modification(self):
        undostack = shiboken6.wrapInstance(_substance_painter.layerstack.undostack(),
                                           QtGui.QUndoStack)
        undostack.clear()

        first_params = layerstack.MirrorSymmetryParams()
        first_params.axis = layerstack.SymmetryAxis.X
        first_params.flip_u = True
        first_params.flip_v = False
        first_params.axis_position = [0.1, 0.0, 0.0]

        self.fill_layer.set_symmetry_parameters(first_params)
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, first_params)

        self.assertEqual(undostack.count(), 1)

        new_params = copy.deepcopy(first_params)
        new_params.flip_u = False
        new_params.axis_position = [0.2, 0.0, 0.0]
        with layerstack.ScopedModification("TestScoped"):
            params = layerstack.MirrorSymmetryParams()
            params.flip_u = new_params.flip_u
            self.fill_layer.set_symmetry_parameters(params)

            params = layerstack.MirrorSymmetryParams()
            params.axis_position = new_params.axis_position
            self.fill_layer.set_symmetry_parameters(params)

        self.assertEqual(undostack.count(), 2)
        self.assertEqual(undostack.undoText(), "TestScoped")

        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, new_params)

        undostack.undo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, first_params)

        undostack.redo()
        params = self.fill_layer.get_symmetry_parameters()
        self.assertSameSymmetryParams(params, new_params)
