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

"""Test Camera."""

import unittest
from sys import platform
from typing import List

import _substance_painter

from . import resources
from substance_painter import display, event, project

if platform == 'darwin':
    # HACK There is some problem on Mac that makes computation less precise
    # when using SDK < 14. Since we are supposed to support SDK 12, instead of
    # deactivating entirely the test we'll just lower the precision. Maybe there
    # is something we can do but for now let's do this.
    _delta = 4
else:
    _delta = 5


class TestCamera(unittest.TestCase):
    """Test Camera."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def assertListAlmostEqual(self, list1: List, list2: List):
        for i in range(len(list1)):
            self.assertAlmostEqual(list1[i], list2[i], _delta)

    def test_bounding_box(self):
        """Test bounding box."""
        bounding_box = project.get_scene_bounding_box()
        self.assertIsNotNone(bounding_box)
        self.assertIsNotNone(bounding_box.dimensions)
        self.assertIsNotNone(bounding_box.center)
        self.assertGreater(bounding_box.radius, 0.0)

    def test_camera_wrong_id(self):
        """Test camera wrong id."""
        camera = display.Camera(9999)
        self.assertRaises(ValueError, lambda: camera.position)

    def test_update_position(self):
        """Test update position."""
        camera = display.Camera.get_default_camera()
        newPosition = [1.0, 1.0, 1.0]
        camera.position = newPosition
        self.assertEqual(camera.position, newPosition)

    def test_update_rotation(self):
        """Test update rotation."""
        camera = display.Camera.get_default_camera()
        newRotation = [90.0, 45.0, 30.0]
        camera.rotation = newRotation
        self.assertListAlmostEqual(camera.rotation, newRotation)

    def test_update_fov(self):
        """Test update fov."""
        camera = display.Camera.get_default_camera()
        newFov = 10.0
        camera.field_of_view = newFov
        self.assertAlmostEqual(camera.field_of_view, newFov, _delta)
        camera.field_of_view = 0.0
        self.assertEqual(camera.field_of_view, 3.0)
        camera.field_of_view = 180.0
        self.assertEqual(camera.field_of_view, 179.0)

    def test_update_focal_length(self):
        """Test update focal length."""
        camera = display.Camera.get_default_camera()
        newFocalLength = 100.0
        camera.focal_length = newFocalLength
        self.assertAlmostEqual(camera.focal_length, newFocalLength, _delta)
        camera.focal_length = 0.0
        self.assertEqual(camera.focal_length, 1.0)
        camera.focal_length = 1000.0
        self.assertEqual(camera.focal_length, 500.0)

    def test_update_focus_distance(self):
        """Test update focus distance."""
        camera = display.Camera.get_default_camera()
        radius = project.get_scene_bounding_box().radius
        newFocusDistance = radius
        camera.focus_distance = newFocusDistance
        self.assertAlmostEqual(camera.focus_distance, newFocusDistance, _delta)
        camera.focus_distance = -1.0
        self.assertEqual(camera.focus_distance, 0.0)
        camera.focus_distance = radius * 20.0
        self.assertAlmostEqual(camera.focus_distance, radius * 10.0, _delta)

    def test_update_aperture(self):
        """Test update aperture."""
        camera = display.Camera.get_default_camera()
        radius = project.get_scene_bounding_box().radius
        newAperture = radius * 0.5
        camera.aperture = newAperture
        self.assertAlmostEqual(camera.aperture, newAperture, _delta)
        camera.aperture = -1.0
        self.assertEqual(camera.aperture, 0.0)
        camera.aperture = radius * 2.0
        self.assertAlmostEqual(camera.aperture, radius, _delta)

    def test_update_orthographic_height(self):
        """Test update orthographic height."""
        camera = display.Camera.get_default_camera()
        newOrthographicHeight = 5.0
        camera.orthographic_height = newOrthographicHeight
        self.assertEqual(camera.orthographic_height, newOrthographicHeight)

    def test_update_projection_type(self):
        """Test update projection type."""
        camera = display.Camera.get_default_camera()
        camera.projection_type = display.CameraProjectionType.Orthographic
        self.assertEqual(camera.projection_type, display.CameraProjectionType.Orthographic)
        camera.projection_type = display.CameraProjectionType.Perspective
        self.assertEqual(camera.projection_type, display.CameraProjectionType.Perspective)

    def test_camera_updated_event(self):
        """Test camera updated event."""

        event_received = list()

        def on_event(event):
            event_received.append(event)

        event.DISPATCHER.connect(event.CameraPropertiesChanged, on_event)

        camera = display.Camera.get_default_camera()
        camera.position = [1.0, 1.0, 1.0]
        self.assertEqual(len(event_received), 1)
        self.assertIsInstance(event_received[0], event.CameraPropertiesChanged)
        self.assertEqual(event_received[0].camera_id, camera._camera_id)

        event.DISPATCHER.disconnect(event.CameraPropertiesChanged, on_event)
