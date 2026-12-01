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

"""Test export textures, no project opened."""

import unittest

from substance_painter import exception, export, resource


class TestExportNoProject(unittest.TestCase):
    """Test export when project is not needed."""

    def test_list_project_textures_no_project(self):
        """Test list project textures with no project"""
        with self.assertRaises(exception.ProjectError):
            export.list_project_textures({})

    def test_export_project_textures_no_project(self):
        """Test export project textures with no project"""
        with self.assertRaises(exception.ProjectError):
            export.export_project_textures({})

    def test_get_default_export_path(self):
        """Test get default export path"""
        export_path = export.get_default_export_path()
        self.assertIsNotNone(export_path)

    def test_list_predefined_export_presets(self):
        """Test list predefined export presets"""
        export_presets = export.list_predefined_export_presets()
        self.assertIsNotNone(export_presets)
        self.assertGreater(len(export_presets), 0)

    def test_list_resource_export_presets(self):
        """Test list resource export presets"""
        export_presets = export.list_resource_export_presets()
        self.assertIsNotNone(export_presets)
        self.assertGreater(len(export_presets), 0)

    def test_resource_preset(self):
        """Test resource export preset"""
        export_presets = export.list_resource_export_presets()
        preset = export_presets[0]
        self.assertIsNotNone(preset)
        self.assertIsNotNone(preset.resource_id)
        self.assertIsNotNone(preset.resource_id.name)
        self.assertIsNotNone(preset.resource_id.url())

        output_maps = preset.list_output_maps()
        self.assertIsNotNone(output_maps)
        self.assertGreater(len(output_maps), 0)

        preset_resources = resource.Resource.retrieve(preset.resource_id)
        self.assertIsNotNone(preset_resources)
        self.assertGreater(len(preset_resources), 0)
        preset_resource = preset_resources[0]
        self.assertIsNotNone(preset_resource)
        self.assertEqual(preset_resource.type(), resource.Type.EXPORT)
        self.assertTrue(resource.Usage.EXPORT in preset_resource.usages())

    def test_scene_is_triangulated_no_project(self):
        """Test scene is triangulated with no project"""
        with self.assertRaises(exception.ProjectError):
            export.scene_is_triangulated()

    def test_scene_has_tessellation_no_project(self):
        """Test scene has tessellation with no project"""
        with self.assertRaises(exception.ProjectError):
            export.scene_has_tessellation()

    def test_mesh_export_no_project(self):
        """Test mesh export with no project"""
        with self.assertRaises(exception.ProjectError):
            export.export_mesh("", export.MeshExportOption.BaseMesh)
