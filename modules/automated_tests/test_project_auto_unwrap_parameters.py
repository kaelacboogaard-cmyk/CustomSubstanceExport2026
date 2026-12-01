##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2026 Adobe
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

"""Test project auto unwrap parameters."""

import unittest

import _substance_painter
import substance_painter as sp

from . import resources


class TestProjectAutoUnwrapParameters(unittest.TestCase):
    """Test project create auto unwrap."""

    @classmethod
    def setUpClass(cls):
        cls.cube_no_uv = resources.get_resource_path("cube_no_uv.obj")

    @unittest.skip("project.create() does not report errors")
    def test_project_create_auto_unwrap_off(self):
        """Test project create without auto unwrap."""
        mesh_file_path = self.cube_no_uv
        settings = sp.project.Settings(auto_unwrap_settings=None)
        with self.assertRaises(RuntimeError):
            sp.project.create(mesh_file_path=mesh_file_path, settings=settings)
            resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 30.0) # <- event never sent because error
            _substance_painter.fiber.run_from_main(sp.project.close)

    def _test_project_create(self, settings):
        mesh_file_path = self.cube_no_uv
        sp.project.create(mesh_file_path=mesh_file_path, settings=settings)
        with resources.wait_project_ready():
            project_options = _substance_painter.project.project_loading_options()
            project_auto_unwrap_options = sp.project._from_private_auto_unwarp_settings(
                project_options["auto_unwrap_settings"])
            self.assertEqual(settings.auto_unwrap_settings, project_auto_unwrap_options)

    def test_project_create_auto_unwrap_default_workflow(self):
        """Test project create auto unwrap with default workflow."""
        auto_unwrap_settings = sp.project.AutoUnwrapSettings(
            margin_size=5.0,
            avoid_elongated_uv_islands=False,
            create_fewer_seams=True,
        )
        settings = sp.project.Settings(
            project_workflow=sp.project.ProjectWorkflow.Default,
            auto_unwrap_settings=auto_unwrap_settings,
        )
        self._test_project_create(settings)

    def test_project_create_auto_unwrap_uvtile_count(self):
        """Test project create auto unwrap with uvtile count."""
        uv_tiles_settings = sp.project.AutoUnwrapUVTilesSettingsUVTilesCount(
            uv_tile_count_max=2,
        )
        auto_unwrap_settings = sp.project.AutoUnwrapSettings(
            margin_size=5.0,
            uv_tiles_settings=uv_tiles_settings,
            avoid_elongated_uv_islands=False,
            create_fewer_seams=True,
        )
        settings = sp.project.Settings(
            project_workflow=sp.project.ProjectWorkflow.UVTile,
            auto_unwrap_settings=auto_unwrap_settings,
        )
        self._test_project_create(settings)

    def test_project_create_auto_unwrap_texel_density(self):
        """Test project create auto unwrap with texel density."""
        uv_tiles_settings = sp.project.AutoUnwrapUVTilesSettingsTexelDensity(
            texel_density=3.0,  # 2.0 to trigger assert in anorigami
            reference_resolution=2048,
        )
        auto_unwrap_settings = sp.project.AutoUnwrapSettings(
            margin_size=5.0,
            uv_tiles_settings=uv_tiles_settings,
            avoid_elongated_uv_islands=True,
            create_fewer_seams=False,
        )
        settings = sp.project.Settings(
            project_workflow=sp.project.ProjectWorkflow.UVTile,
            auto_unwrap_settings=auto_unwrap_settings,
        )
        self._test_project_create(settings)

    def _test_project_reload(self, settings, code):
        mesh_file_path = self.cube_no_uv
        with resources.new_default_project():
            status = resources.reload_mesh(mesh_file_path, settings)
            self.assertEqual(status, code)

    def test_project_reload_auto_unwrap_off(self):
        """Test project reload with auto unwrap off."""
        auto_unwrap_settings = None
        settings = sp.project.MeshReloadingSettings(
            preserve_strokes=False,
            auto_unwrap_settings=auto_unwrap_settings,
        )
        self._test_project_reload(settings, sp.project.ReloadMeshStatus.ERROR)

    def test_project_reload_auto_unwrap_default_workflow(self):
        """Test project reload with auto unwrap in default workflow."""
        auto_unwrap_settings = sp.project.AutoUnwrapSettings()
        settings = sp.project.MeshReloadingSettings(
            preserve_strokes=False,
            auto_unwrap_settings=auto_unwrap_settings,
        )
        self._test_project_reload(settings, sp.project.ReloadMeshStatus.SUCCESS)
