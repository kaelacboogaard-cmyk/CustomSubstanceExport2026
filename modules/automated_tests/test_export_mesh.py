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

"""Test export mesh."""

import os
import unittest

import _substance_painter

from . import resources
from substance_painter import export, event, project


class TestExportMesh(unittest.TestCase):
    """Test export mesh."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_scene_is_triangulated(self):
        """Test scene is triangulated"""
        self.assertFalse(export.scene_is_triangulated())

    def test_scene_has_tessellation(self):
        """Test scene has tessellation"""
        self.assertFalse(export.scene_has_tessellation())

    def test_export_mesh(self):
        """Test export mesh"""
        filepath = export.get_default_export_path() + "/automated_test_cymourai.obj"
        result = export.export_mesh(filepath, export.MeshExportOption.BaseMesh)
        print(result.message)
        self.assertEqual(result.status, export.ExportStatus.Success)
        #cleanup
        os.remove(filepath)

    def test_export_mesh_with_wrong_option(self):
        """Test export mesh with wrong option"""
        with self.assertRaises(ValueError):
            export.export_mesh(export.get_default_export_path() + "/automated_test_cymourai.obj",
                               export.MeshExportOption.TessellationRecomputeNormals)
