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

"""Test export resolution."""

import os
import unittest
import _substance_painter
import substance_painter as sp

from . import resources
from tempfile import TemporaryDirectory


class TestExportResolution(unittest.TestCase):
    """Test export resolution."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
        cls._output_path = TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(sp.project.close)

    def _test_export_resolution(self, params):
        sizeLog2 = params["sizeLog2"]

        def filename(sizeLog2):
            args = '_'.join([str(2**x) for x in sizeLog2])
            return f'$mesh_$textureSet_BaseColor_{args}'

        maps = [{
            'channels': [{
                'destChannel': 'R',
                'srcChannel': 'R',
                'srcMapName': 'basecolor',
                'srcMapType': 'documentMap',
                'srcPath': ''
            }, {
                'destChannel': 'G',
                'srcChannel': 'G',
                'srcMapName': 'basecolor',
                'srcMapType': 'documentMap',
                'srcPath': ''
            }, {
                'destChannel': 'B',
                'srcChannel': 'B',
                'srcMapName': 'basecolor',
                'srcMapType': 'documentMap',
                'srcPath': ''
            }],
            'fileName':
            filename(sizeLog2),
            'parameters': {
                'fileFormat': 'bmp',
                'bitDepth': '8',
                'dithering': False
            }
        }]

        preset = {"name": "BaseColor", "maps": maps}

        config = {
            "exportPath":
            self._output_path.name,
            "exportShaderParams":
            False,
            "defaultExportPreset":
            preset["name"],
            "exportPresets": [preset],
            "exportList": [{
                "rootPath": sp.textureset.all_texture_sets()[0].name,
            }],
            "exportParameters": [{
                "parameters": {
                    "paddingAlgorithm": "transparent",
                    "dilationDistance": 0,
                    "fileFormat": "bmp",
                    "bitDepth": "8",
                    "dithering": False,
                    **params,
                }
            }]
        }

        result = sp.export.export_project_textures(config)
        self.assertEqual(result.status, sp.export.ExportStatus.Success)

        for _, v in result.textures.items():
            for output_file_path in v:
                _substance_painter.export.test_resolution(output_file_path, sizeLog2)


parameters = [
    # square
    {
        "sizeLog2": [7, 7]
    },
    {
        "sizeLog2": [8, 8]
    },
    {
        "sizeLog2": [9, 9]
    },
    {
        "sizeLog2": [10, 10]
    },
    {
        "sizeLog2": [11, 11]
    },
    {
        "sizeLog2": [12, 12]
    },
    {
        "sizeLog2": [13, 13]
    },
    # non square
    {
        "sizeLog2": [8, 7]
    },
    {
        "sizeLog2": [9, 8]
    },
    {
        "sizeLog2": [10, 9]
    },
    {
        "sizeLog2": [11, 10]
    },
    {
        "sizeLog2": [12, 11]
    },
]

for params in parameters:
    resolution = 'x'.join([str(2**x) for x in params["sizeLog2"]])
    test_name = f"test_export_resolution_{resolution}"

    def test_case(self, scoped=params):
        self._test_export_resolution(scoped)

    test_case.__name__ = test_name
    setattr(TestExportResolution, test_name, test_case)
