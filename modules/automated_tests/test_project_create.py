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

"""Test project create."""

import unittest

import _substance_painter
import substance_painter

from . import resources


class TestProjectCreate(unittest.TestCase):
    """Test project create."""

    def _test_project_create_gltf(self, invert_normal_maps, expected_cs_override):
        """Test project create from GLTF mesh using normal map inversion option."""
        try:
            project_settings = substance_painter.project.Settings()
            project_settings.mesh_settings = substance_painter.project.GltfSettings(
                invert_normal_maps)

            substance_painter.project.create(mesh_file_path=resources.cube_normal_map_mesh(),
                                             settings=project_settings)

            resources.fiber_wait_for_event(substance_painter.event.ProjectEditionEntered, 20.0)

            imported_textures_layer = substance_painter.layerstack.get_root_layer_nodes(
                substance_painter.textureset.get_active_stack())[-1]
            source_normal = imported_textures_layer.get_source(
                substance_painter.textureset.ChannelType.Normal)
            self.assertEqual(source_normal.get_color_space(), expected_cs_override)
        finally:
            _substance_painter.fiber.run_from_main(substance_painter.project.close)

    def test_project_create_gltf_normal_default(self):
        """Test project create from GLTF mesh using default normal syscoord (OpenGL)."""
        self._test_project_create_gltf(
            False, substance_painter.colormanagement.NormalColorSpace.NormalXYZRight)

    def test_project_create_gltf_normal_inversed(self):
        """Test project create from GLTF mesh using normal map inversion option (DirectX)."""
        self._test_project_create_gltf(
            True, substance_painter.colormanagement.NormalColorSpace.NormalXYZLeft)
