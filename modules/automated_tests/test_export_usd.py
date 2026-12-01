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

"""Test USD export.

Check exported USD material validity
"""

import glob
import os
import re
import shutil
import tempfile
import unittest

import _substance_painter

from . import resources
from substance_painter import export, event, project


class TestExportUsd(unittest.TestCase):
    """Test USD export."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(event.ProjectEditionEntered, 2.0)
        cls.export_dir = tempfile.mkdtemp(prefix="test_export_usd_")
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
            cls.export_dir,
            "exportPresets": [],
            "exportShaderParams":
            False,
            "exportUSD":
            True
        }

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(project.close)
        #shutil.rmtree(cls.export_dir, ignore_errors=True)

    def _export_textures_and_usd(self):
        result = export.export_project_textures(self.export_config)
        self.assertEqual(result.status, export.ExportStatus.Success)
        return result

    def _material_usda_files(self):
        material_usda_files = glob.glob(os.path.join(self.export_dir, "*.material.usda"))
        self.assertGreater(
            len(material_usda_files), 0,
            "no *.material.usda file was produced by the USD export")
        return material_usda_files

    def test_export_produces_valid_material_usda(self):
        """Test USD export produces a *.material.usda file with valid content.

        Checks, in a single export, that:
        - at least one *.material.usda file is produced
        - each file starts with a valid USD file header
        - each file declares at least one shader prim
        - every "uniform" shader attribute has an authored value (regression test:
          covers "uniform token info:id" specifically, as
          well as any other uniform-variability attribute, e.g.
          "uniform vector3f inputs:transmission_scatter", since the underlying bug
          affected more than just TfToken-typed attributes)
        """
        self._export_textures_and_usd()

        # Matches e.g. "uniform token info:id" or "uniform vector3f inputs:foo", capturing
        # whether it is followed by "=" (has a value) before the next attribute/prim.
        uniform_attr_re = re.compile(r'uniform\s+\S+\s+[\w:]+(\s*=|\s*\n)')

        for material_usda_path in self._material_usda_files():
            with self.subTest(material_usda_path=material_usda_path):
                with open(material_usda_path, "r") as f:
                    content = f.read()

                first_line = content.splitlines()[0] if content else ""
                self.assertTrue(
                    first_line.startswith("#usda"),
                    f"{material_usda_path} does not start with a '#usda' header, got: "
                    f"{first_line!r}")

                self.assertIn(
                    'def Shader "', content,
                    f"no 'def Shader' prim found in {material_usda_path}")

                missing_value = [
                    m.group(0) for m in uniform_attr_re.finditer(content)
                    if not m.group(1).strip().startswith("=")
                ]
                self.assertEqual(
                    len(missing_value), 0,
                    f"{len(missing_value)} uniform attribute(s) missing a value in "
                    f"{material_usda_path}: {missing_value}")

    def test_export_mesh_as_usd(self):
        """Test exporting the mesh alone (no textures) as USD succeeds"""
        usd_path = os.path.join(self.export_dir, "mesh_only.usd")

        export_option = export.MeshExportOption.BaseMesh
        if not export.scene_is_triangulated():
            export_option = export.MeshExportOption.TriangulatedMesh
        if export.scene_has_tessellation():
            export_option = export.MeshExportOption.TessellationNormalsBaseMesh

        result = export.export_mesh(usd_path, export_option)
        self.assertEqual(result.status, export.ExportStatus.Success)
        self.assertTrue(
            os.path.isfile(usd_path), f"export_mesh did not create {usd_path}")
