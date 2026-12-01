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

"""Test export textures."""

import unittest

import _substance_painter

from typing import Dict, List, Tuple
from . import resources
from substance_painter import export, event, project, textureset


class TestExportTextures(unittest.TestCase):
    """Test export textures."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.export_config = {
            "defaultExportPreset":
            "export-preset-generator://doc-channel-normal-no-alpha",
            "exportList": [{
                "rootPath": "cymourai"
            }],
            "exportMeshTessellation":
            False,
            "exportParameters": [{
                "filter": {},
                "parameters": {
                    "dilationDistance": 16,
                    "paddingAlgorithm": "infinite"
                }
            }],
            "exportPath":
            "",
            "exportPresets": [],
            "exportShaderParams":
            False,
            "exportUSD":
            False
        }

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)

    def test_list_project_textures_wrong_config(self):
        """Test list project textures with wrong config"""
        with self.assertRaises(ValueError):
            export.list_project_textures({})

    def test_list_project_textures(self):
        """Test list project textures"""
        textures = export.list_project_textures(self.export_config)
        self.assertIsNotNone(textures)
        self.assertGreater(len(textures), 0)

    def test_export_project_textures_wrong_config(self):
        """Test export project textures with wrong config"""
        with self.assertRaises(ValueError):
            export.export_project_textures({})

    def test_export_project_textures(self):
        """Test export project textures"""
        result = export.export_project_textures(self.export_config)

        self.assertEqual(result.status, export.ExportStatus.Success)
        self.assertIsNotNone(result.textures)
        self.assertGreater(len(result.textures), 0)

    def test_predefined_preset(self):
        """Test predefined export preset"""
        export_presets = export.list_predefined_export_presets()
        self.assertIsNotNone(export_presets)
        self.assertGreater(len(export_presets), 0)
        preset = export_presets[0]
        self.assertIsNotNone(preset)
        self.assertIsNotNone(preset.name)
        self.assertIsNotNone(preset.url)
        stack = textureset.get_active_stack()
        output_maps = preset.list_output_maps(stack)
        self.assertIsNotNone(output_maps)
        self.assertGreater(len(output_maps), 0)
