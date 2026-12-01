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

"""Test export fileformats and bitdepth."""

import os
import unittest
import _substance_painter
import substance_painter as sp

from . import resources
from tempfile import TemporaryDirectory


class TestExportFileformatBitdepth(unittest.TestCase):
    """Test export fileformat bitdepth."""

    @classmethod
    def setUpClass(cls):
        _substance_painter.project.create_default_project()
        resources.fiber_wait_for_event(sp.event.ProjectEditionEntered, 2.0)
        cls._output_path = TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        _substance_painter.fiber.run_from_main(sp.project.close)

    def _test_export_fileformat_and_bitdepth(self, params):
        fileformat = params["fileFormat"]
        bitdepth = params["bitDepth"]
        dithering = params["dithering"]

        filename = f"$mesh_$textureSet_{fileformat}_{bitdepth}_{dithering}_BaseColor"
        if fileformat in ["psd", "sbsar"]:
            export_path = os.path.join(self._output_path.name,
                                       f"{fileformat}_{bitdepth}_{dithering}")
            os.makedirs(export_path, exist_ok=True)
        else:
            export_path = self._output_path.name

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
            filename,
            'parameters': {
                'fileFormat': 'png',
                'bitDepth': '8',
                'dithering': False
            }
        }]

        preset = {"name": "BaseColor", "maps": maps}

        config = {
            "exportPath":
            export_path,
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
                    **params,
                }
            }]
        }

        result = sp.export.export_project_textures(config)
        self.assertEqual(result.status, sp.export.ExportStatus.Success)

        self.assertEqual(len(result.textures), 1)  # one texture set one uv tile
        textures = list(result.textures.values())[0]

        self.assertEqual(len(textures), 1)  # one map exported per uv tile per texture set
        output_file_path = textures[0]

        _substance_painter.export.test_fileformat_bitdepth_dithering(output_file_path, fileformat,
                                                                     bitdepth)


parameters = [
    # bmp
    {
        "fileFormat": "bmp",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "bmp",
        "bitDepth": "8",
        "dithering": True
    },
    # jpeg
    {
        "fileFormat": "jpeg",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "jpeg",
        "bitDepth": "8",
        "dithering": True
    },
    # jng
    {
        "fileFormat": "jng",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "jng",
        "bitDepth": "8",
        "dithering": True
    },
    # targa
    {
        "fileFormat": "tga",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "tga",
        "bitDepth": "8",
        "dithering": True
    },
    # webp
    {
        "fileFormat": "webp",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "webp",
        "bitDepth": "8",
        "dithering": True
    },
    # pgm
    # {"fileFormat": "pgm", "bitDepth": "8", "dithering": False},  # wrong bit depth
    # {"fileFormat": "pgm", "bitDepth": "8", "dithering": True},  # wrong bit depth
    {
        "fileFormat": "pgm",
        "bitDepth": "16",
        "dithering": False
    },
    # png
    {
        "fileFormat": "png",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "png",
        "bitDepth": "8",
        "dithering": True
    },
    {
        "fileFormat": "png",
        "bitDepth": "16",
        "dithering": False
    },
    # j2k
    {
        "fileFormat": "j2k",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "j2k",
        "bitDepth": "8",
        "dithering": True
    },
    {
        "fileFormat": "j2k",
        "bitDepth": "16",
        "dithering": False
    },
    # jp2
    {
        "fileFormat": "jp2",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "jp2",
        "bitDepth": "8",
        "dithering": True
    },
    {
        "fileFormat": "jp2",
        "bitDepth": "16",
        "dithering": False
    },
    # psd
    {
        "fileFormat": "psd",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "psd",
        "bitDepth": "8",
        "dithering": True
    },
    {
        "fileFormat": "psd",
        "bitDepth": "16",
        "dithering": False
    },
    # exr
    {
        "fileFormat": "exr",
        "bitDepth": "16f",
        "dithering": False
    },
    {
        "fileFormat": "exr",
        "bitDepth": "32f",
        "dithering": False
    },
    # hdr
    {
        "fileFormat": "hdr",
        "bitDepth": "32f",
        "dithering": False
    },
    # tiff
    {
        "fileFormat": "tiff",
        "bitDepth": "8",
        "dithering": False
    },
    {
        "fileFormat": "tiff",
        "bitDepth": "8",
        "dithering": True
    },
    {
        "fileFormat": "tiff",
        "bitDepth": "16",
        "dithering": False
    },
    {
        "fileFormat": "tiff",
        "bitDepth": "32f",
        "dithering": False
    },
]

for params in parameters:
    test_name = f"test_export_format_%s_bitdepth_%s" % (params["fileFormat"], params["bitDepth"])
    if params["dithering"]:
        test_name = test_name + "_dithering"

    def test_case(self, scoped=params):
        self._test_export_fileformat_and_bitdepth(scoped)

    test_case.__name__ = test_name
    setattr(TestExportFileformatBitdepth, test_name, test_case)
