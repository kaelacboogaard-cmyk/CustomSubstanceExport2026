##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2021 Adobe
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

"""Test project mesh update."""

import unittest
import os.path

import substance_painter.project

import _substance_painter.fiber

from . import resources


class TestMeshUpdate(unittest.TestCase):
    """Test project mesh update."""

    def test_replace_mesh_failure(self):
        """Test unsuccessfull replacement of project mesh."""

        with resources.new_default_project():
            self.assertEqual(substance_painter.project.last_imported_mesh_path(), "")
            state = resources.reload_mesh(
                "not_a_valid_mesh_path",
                substance_painter.project.MeshReloadingSettings())
            self.assertEqual(state, substance_painter.project.ReloadMeshStatus.ERROR)
            self.assertEqual(substance_painter.project.last_imported_mesh_path(), "")

    def test_replace_mesh_success(self):
        """Test successfull replacement of project mesh."""

        with resources.new_default_project():
            self.assertEqual(substance_painter.project.last_imported_mesh_path(), "")
            state = resources.reload_mesh(
                resources.test_uv_tile_mesh_path(),
                substance_painter.project.MeshReloadingSettings(False, False))
            self.assertEqual(state, substance_painter.project.ReloadMeshStatus.SUCCESS)
            self.assertEqual(os.path.normpath(substance_painter.project.last_imported_mesh_path()),
                             os.path.normpath(resources.test_uv_tile_mesh_path()))

    def test_replace_mesh_cubes_success(self):
        """Test successfull replacement of project mesh."""

        with resources.create_project(resources.get_resource_path("cubes_2_ts.fbx")):
            self.assertEqual(os.path.normpath(substance_painter.project.last_imported_mesh_path()),
                             os.path.normpath(resources.test_2_ts_mesh_path()))
            state = resources.reload_mesh(
                resources.test_1_ts_mesh_path(),
                substance_painter.project.MeshReloadingSettings(False, False))
            self.assertEqual(state, substance_painter.project.ReloadMeshStatus.SUCCESS)
            self.assertEqual(os.path.normpath(substance_painter.project.last_imported_mesh_path()),
                             os.path.normpath(resources.test_1_ts_mesh_path()))
